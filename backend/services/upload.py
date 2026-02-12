from __future__ import annotations

import json
import hashlib
import uuid
from pathlib import Path
from dataclasses import dataclass
import boto3
import redis
from botocore.client import Config
from backend.config import get_settings
from backend.utils.assertions import require

SUPPORTED_EXTENSIONS = {'mp4', 'mov', 'mkv', 'webm', 'avi'}
LOCAL_UPLOAD_ROOT = Path('/tmp/editor-local-uploads')


@dataclass
class UploadSession:
    session_id: str
    project_id: str
    upload_id: str
    key: str
    filename: str
    total_size: int
    parts_count: int


class UploadService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.s3 = boto3.client(
            's3',
            endpoint_url=self.settings.s3_endpoint_url,
            region_name=self.settings.s3_region,
            aws_access_key_id=self.settings.s3_access_key,
            aws_secret_access_key=self.settings.s3_secret_key,
            config=Config(signature_version='s3v4'),
        )
        self.redis = redis.from_url(self.settings.redis_url, decode_responses=True)
        LOCAL_UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
        (LOCAL_UPLOAD_ROOT / 'sessions').mkdir(parents=True, exist_ok=True)
        (LOCAL_UPLOAD_ROOT / 'parts').mkdir(parents=True, exist_ok=True)
        (LOCAL_UPLOAD_ROOT / 'files').mkdir(parents=True, exist_ok=True)

    def initiate_multipart_upload(self, project_id: str, filename: str, total_size: int) -> UploadSession:
        ext = filename.split('.')[-1].lower()
        require(ext in SUPPORTED_EXTENSIONS, f'unsupported file extension: {ext}')
        require(total_size <= self.settings.upload_max_bytes, f'file exceeds max size: {total_size}')

        parts_count = max(1, (total_size + self.settings.upload_chunk_size_bytes - 1) // self.settings.upload_chunk_size_bytes)

        try:
            key = f'uploads/{project_id}/{uuid.uuid4()}-{filename}'
            result = self.s3.create_multipart_upload(Bucket=self.settings.s3_bucket, Key=key)
            upload_id = result['UploadId']
            session_id = str(uuid.uuid4())

            session = UploadSession(
                session_id=session_id,
                project_id=project_id,
                upload_id=upload_id,
                key=key,
                filename=filename,
                total_size=total_size,
                parts_count=parts_count,
            )
            redis_key = self._redis_session_key(session_id)
            self.redis.setex(redis_key, 24 * 3600, json.dumps(session.__dict__))
            return session
        except Exception:
            session_id = f'local-{uuid.uuid4()}'
            upload_id = f'local-upload-{uuid.uuid4()}'
            key = f'local/{project_id}/{upload_id}-{filename}'
            session = UploadSession(
                session_id=session_id,
                project_id=project_id,
                upload_id=upload_id,
                key=key,
                filename=filename,
                total_size=total_size,
                parts_count=parts_count,
            )
            self._save_local_session(session)
            return session

    def generate_part_url(self, session_id: str, part_number: int) -> str:
        session = self.get_session(session_id)
        require(1 <= part_number <= session.parts_count, f'invalid part number: {part_number}')
        if session_id.startswith('local-'):
            return f'/api/projects/{session.project_id}/upload/{session_id}/part/{part_number}/direct'
        return self.s3.generate_presigned_url(
            'upload_part',
            Params={
                'Bucket': self.settings.s3_bucket,
                'Key': session.key,
                'UploadId': session.upload_id,
                'PartNumber': part_number,
            },
            ExpiresIn=3600,
        )

    def complete_upload(self, session_id: str, parts: list[dict]) -> dict:
        session = self.get_session(session_id)
        require(len(parts) > 0, 'no parts provided')
        if session_id.startswith('local-'):
            merged_path = self._merge_local_parts(session, parts)
            self._delete_local_session(session_id)
            return {
                's3_key': f'local://{merged_path}',
                'filename': session.filename,
                'total_size': session.total_size,
                'etag': self._compute_file_md5(Path(merged_path)),
                'location': merged_path,
            }
        completed = self.s3.complete_multipart_upload(
            Bucket=self.settings.s3_bucket,
            Key=session.key,
            UploadId=session.upload_id,
            MultipartUpload={'Parts': parts},
        )
        self.redis.delete(self._redis_session_key(session_id))
        return {
            's3_key': session.key,
            'filename': session.filename,
            'total_size': session.total_size,
            'etag': completed.get('ETag'),
            'location': completed.get('Location'),
        }

    def get_session(self, session_id: str) -> UploadSession:
        if session_id.startswith('local-'):
            return self._load_local_session(session_id)
        data = self.redis.get(self._redis_session_key(session_id))
        require(data is not None, f'upload session not found: {session_id}')
        raw = json.loads(data)
        return UploadSession(**raw)

    def store_part_direct(self, session_id: str, part_number: int, content: bytes) -> str:
        session = self._load_local_session(session_id)
        require(1 <= part_number <= session.parts_count, f'invalid part number: {part_number}')

        part_dir = LOCAL_UPLOAD_ROOT / 'parts' / session_id
        part_dir.mkdir(parents=True, exist_ok=True)
        part_path = part_dir / f'{part_number}.part'
        part_path.write_bytes(content)

        return hashlib.md5(content).hexdigest()

    @staticmethod
    def _redis_session_key(session_id: str) -> str:
        return f'upload:session:{session_id}'

    @staticmethod
    def _local_session_path(session_id: str) -> Path:
        return LOCAL_UPLOAD_ROOT / 'sessions' / f'{session_id}.json'

    def _save_local_session(self, session: UploadSession) -> None:
        path = self._local_session_path(session.session_id)
        path.write_text(json.dumps(session.__dict__), encoding='utf-8')

    def _load_local_session(self, session_id: str) -> UploadSession:
        path = self._local_session_path(session_id)
        require(path.exists(), f'upload session not found: {session_id}')
        return UploadSession(**json.loads(path.read_text(encoding='utf-8')))

    def _delete_local_session(self, session_id: str) -> None:
        session_path = self._local_session_path(session_id)
        if session_path.exists():
            session_path.unlink()
        part_dir = LOCAL_UPLOAD_ROOT / 'parts' / session_id
        if part_dir.exists():
            for file in part_dir.iterdir():
                file.unlink()
            part_dir.rmdir()

    def _merge_local_parts(self, session: UploadSession, parts: list[dict]) -> str:
        part_dir = LOCAL_UPLOAD_ROOT / 'parts' / session.session_id
        require(part_dir.exists(), f'missing part directory for session: {session.session_id}')

        output_dir = LOCAL_UPLOAD_ROOT / 'files' / session.project_id
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f'{session.upload_id}-{session.filename}'

        with output_path.open('wb') as destination:
            for entry in sorted(parts, key=lambda item: int(item['PartNumber'])):
                part_number = int(entry['PartNumber'])
                part_path = part_dir / f'{part_number}.part'
                require(part_path.exists(), f'missing uploaded part: {part_number}')
                destination.write(part_path.read_bytes())

        require(output_path.exists() and output_path.stat().st_size > 0, 'merged upload output is empty')
        return str(output_path)

    @staticmethod
    def _compute_file_md5(path: Path) -> str:
        digest = hashlib.md5()
        with path.open('rb') as file_obj:
            for chunk in iter(lambda: file_obj.read(1024 * 1024), b''):
                digest.update(chunk)
        return digest.hexdigest()
