import json
import uuid
from dataclasses import dataclass
import boto3
import redis
from botocore.client import Config
from backend.config import get_settings
from backend.utils.assertions import require

SUPPORTED_EXTENSIONS = {'mp4', 'mov', 'mkv', 'webm', 'avi'}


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

    def initiate_multipart_upload(self, project_id: str, filename: str, total_size: int) -> UploadSession:
        ext = filename.split('.')[-1].lower()
        require(ext in SUPPORTED_EXTENSIONS, f'unsupported file extension: {ext}')
        require(total_size <= self.settings.upload_max_bytes, f'file exceeds max size: {total_size}')

        key = f'uploads/{project_id}/{uuid.uuid4()}-{filename}'
        result = self.s3.create_multipart_upload(Bucket=self.settings.s3_bucket, Key=key)
        upload_id = result['UploadId']
        session_id = str(uuid.uuid4())
        parts_count = max(1, (total_size + self.settings.upload_chunk_size_bytes - 1) // self.settings.upload_chunk_size_bytes)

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

    def generate_part_url(self, session_id: str, part_number: int) -> str:
        session = self.get_session(session_id)
        require(1 <= part_number <= session.parts_count, f'invalid part number: {part_number}')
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
        data = self.redis.get(self._redis_session_key(session_id))
        require(data is not None, f'upload session not found: {session_id}')
        raw = json.loads(data)
        return UploadSession(**raw)

    @staticmethod
    def _redis_session_key(session_id: str) -> str:
        return f'upload:session:{session_id}'
