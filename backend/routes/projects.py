from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.exc import OperationalError
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.db import get_db
from backend.models.project import Edit, Highlight, Project, SourceVideo, Transcript
from backend.schemas import ApiError
from backend.services import local_store
from backend.services.upload import UploadService
from backend.tasks.processing import enqueue_processing_chain
from backend.utils.sse import publish_progress

router = APIRouter(prefix='/api/projects', tags=['projects'])


class CreateProjectRequest(BaseModel):
    userId: str
    name: str = Field(min_length=1, max_length=255)


class CreateProjectResponse(BaseModel):
    id: str
    userId: str
    name: str
    createdAt: str


class InitUploadRequest(BaseModel):
    filename: str
    totalSize: int = Field(gt=0)


class InitUploadResponse(BaseModel):
    sessionId: str
    uploadId: str
    key: str
    chunkSize: int
    partsCount: int


class PartUrlResponse(BaseModel):
    url: str


class CompleteUploadRequest(BaseModel):
    sessionId: str
    parts: list[dict]
    duration: float
    resolutionW: int
    resolutionH: int
    fps: float
    codec: str | None = None


class CompleteUploadResponse(BaseModel):
    sourceVideoId: str
    processingJobId: str
    immediateReady: bool = False


def _parse_uuid(raw: str, code: str, label: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=ApiError(error=f'Invalid {label}', code=code, details=str(exc), retryable=False).model_dump(),
        ) from exc


@router.post('', response_model=CreateProjectResponse)
def create_project(payload: CreateProjectRequest, db: Session = Depends(get_db)):
    user_id = _parse_uuid(payload.userId, 'INVALID_USER_ID', 'user id')
    try:
        project = Project(user_id=user_id, name=payload.name)
        db.add(project)
        db.commit()
        db.refresh(project)
        return CreateProjectResponse(id=str(project.id), userId=str(project.user_id), name=project.name, createdAt=project.created_at.isoformat())
    except OperationalError:
        # Local fallback for environments without PostgreSQL.
        project = local_store.create_project(str(user_id), payload.name)
        return CreateProjectResponse(id=project['id'], userId=project['userId'], name=project['name'], createdAt=project['createdAt'])


@router.get('/{project_id}')
def get_project(project_id: str, db: Session = Depends(get_db)):
    try:
        project = db.get(Project, _parse_uuid(project_id, 'INVALID_PROJECT_ID', 'project id'))
        if project is None:
            raise HTTPException(status_code=404, detail=ApiError(error='Project not found', code='PROJECT_NOT_FOUND', retryable=False).model_dump())

        latest_source = db.execute(
            select(SourceVideo).where(SourceVideo.project_id == project.id).order_by(SourceVideo.created_at.desc())
        ).scalar_one_or_none()
        latest_edit = db.execute(select(Edit).where(Edit.project_id == project.id).order_by(Edit.version.desc())).scalar_one_or_none()

        return {
            'id': str(project.id),
            'name': project.name,
            'createdAt': project.created_at.isoformat(),
            'sourceVideo': (
                None
                if latest_source is None
                else {
                    'id': str(latest_source.id),
                    'status': latest_source.status,
                    'duration': latest_source.duration,
                    'resolution': {'width': latest_source.resolution_w, 'height': latest_source.resolution_h},
                }
            ),
            'latestEdit': None if latest_edit is None else {'id': str(latest_edit.id), 'version': latest_edit.version},
        }
    except OperationalError:
        project = local_store.get_project(project_id)
        if project is None:
            raise HTTPException(status_code=404, detail=ApiError(error='Project not found', code='PROJECT_NOT_FOUND', retryable=False).model_dump())
        return project


@router.delete('/{project_id}')
def delete_project(project_id: str, db: Session = Depends(get_db)):
    try:
        project = db.get(Project, _parse_uuid(project_id, 'INVALID_PROJECT_ID', 'project id'))
        if project is None:
            raise HTTPException(status_code=404, detail=ApiError(error='Project not found', code='PROJECT_NOT_FOUND', retryable=False).model_dump())
        db.delete(project)
        db.commit()
        return {'deleted': True, 'projectId': project_id}
    except OperationalError:
        deleted = local_store.delete_project(project_id)
        if not deleted:
            raise HTTPException(status_code=404, detail=ApiError(error='Project not found', code='PROJECT_NOT_FOUND', retryable=False).model_dump())
        return {'deleted': True, 'projectId': project_id}


@router.post('/{project_id}/upload', response_model=InitUploadResponse)
def initiate_upload(project_id: str, payload: InitUploadRequest, db: Session = Depends(get_db)):
    project_uuid = _parse_uuid(project_id, 'INVALID_PROJECT_ID', 'project id')
    try:
        project = db.get(Project, project_uuid)
        if project is None:
            raise HTTPException(status_code=404, detail=ApiError(error='Project not found', code='PROJECT_NOT_FOUND', retryable=False).model_dump())
    except OperationalError:
        project = local_store.get_project(project_id)
        if project is None:
            raise HTTPException(status_code=404, detail=ApiError(error='Project not found', code='PROJECT_NOT_FOUND', retryable=False).model_dump())

    service = UploadService()
    try:
        session = service.initiate_multipart_upload(project_id, payload.filename, payload.totalSize)
    except AssertionError as exc:
        raise HTTPException(status_code=400, detail=ApiError(error='Upload validation failed', code='UPLOAD_INVALID', details=str(exc), retryable=False).model_dump()) from exc

    return InitUploadResponse(sessionId=session.session_id, uploadId=session.upload_id, key=session.key, chunkSize=service.settings.upload_chunk_size_bytes, partsCount=session.parts_count)


@router.get('/{project_id}/upload/{session_id}/part/{part_number}', response_model=PartUrlResponse)
def get_upload_part_url(project_id: str, session_id: str, part_number: int):
    _parse_uuid(project_id, 'INVALID_PROJECT_ID', 'project id')
    service = UploadService()
    try:
        url = service.generate_part_url(session_id, part_number)
    except AssertionError as exc:
        raise HTTPException(status_code=400, detail=ApiError(error='Unable to generate part URL', code='UPLOAD_PART_URL_FAILED', details=str(exc), retryable=True).model_dump()) from exc
    return PartUrlResponse(url=url)


@router.put('/{project_id}/upload/{session_id}/part/{part_number}/direct')
async def upload_part_direct(project_id: str, session_id: str, part_number: int, request: Request):
    _parse_uuid(project_id, 'INVALID_PROJECT_ID', 'project id')
    service = UploadService()
    body = await request.body()
    try:
        etag = service.store_part_direct(session_id, part_number, body)
    except AssertionError as exc:
        raise HTTPException(status_code=400, detail=ApiError(error='Direct part upload failed', code='UPLOAD_PART_DIRECT_FAILED', details=str(exc), retryable=True).model_dump()) from exc
    return Response(status_code=200, headers={'ETag': f'"{etag}"'})


@router.post('/{project_id}/upload/complete', response_model=CompleteUploadResponse)
def complete_upload(project_id: str, payload: CompleteUploadRequest, db: Session = Depends(get_db)):
    project_uuid = _parse_uuid(project_id, 'INVALID_PROJECT_ID', 'project id')
    service = UploadService()
    try:
        completed = service.complete_upload(payload.sessionId, payload.parts)
    except AssertionError as exc:
        raise HTTPException(status_code=400, detail=ApiError(error='Upload completion failed', code='UPLOAD_COMPLETE_FAILED', details=str(exc), retryable=True).model_dump()) from exc

    try:
        project = db.get(Project, project_uuid)
        if project is None:
            raise HTTPException(status_code=404, detail=ApiError(error='Project not found', code='PROJECT_NOT_FOUND', retryable=False).model_dump())

        source = SourceVideo(
            project_id=project_uuid,
            s3_key=completed['s3_key'],
            duration=payload.duration,
            resolution_w=payload.resolutionW,
            resolution_h=payload.resolutionH,
            fps=payload.fps,
            codec=payload.codec,
            file_size_bytes=completed['total_size'],
            status='processing',
            created_at=datetime.now(timezone.utc),
        )
        db.add(source)
        db.commit()
        db.refresh(source)

        job_id = enqueue_processing_chain(project_id, str(source.id))
        return CompleteUploadResponse(sourceVideoId=str(source.id), processingJobId=job_id, immediateReady=False)
    except OperationalError:
        project = local_store.get_project(project_id)
        if project is None:
            raise HTTPException(status_code=404, detail=ApiError(error='Project not found', code='PROJECT_NOT_FOUND', retryable=False).model_dump())

        local_source_id = str(uuid.uuid4())
        local_job_id = f'local-{uuid.uuid4()}'
        local_store.upsert_source_video(
            project_id=project_id,
            source_video_id=local_source_id,
            status='ready',
            duration=payload.duration,
            resolution_w=payload.resolutionW,
            resolution_h=payload.resolutionH,
        )
        publish_progress(
            f'project:{project_id}:source',
            {'step': 'score', 'progress': 100, 'message': 'Upload complete (local mode)', 'status': 'ready'},
        )
        return CompleteUploadResponse(sourceVideoId=local_source_id, processingJobId=local_job_id, immediateReady=True)


@router.get('/{project_id}/transcript')
def get_transcript(project_id: str, db: Session = Depends(get_db)):
    project_uuid = _parse_uuid(project_id, 'INVALID_PROJECT_ID', 'project id')
    source = db.execute(select(SourceVideo).where(SourceVideo.project_id == project_uuid).order_by(SourceVideo.created_at.desc())).scalar_one_or_none()
    if source is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Source video not found', code='SOURCE_NOT_FOUND', retryable=False).model_dump())

    transcript = db.execute(select(Transcript).where(Transcript.source_video_id == source.id).order_by(Transcript.created_at.desc())).scalar_one_or_none()
    if transcript is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Transcript not found', code='TRANSCRIPT_NOT_FOUND', retryable=True).model_dump())

    return {'language': transcript.language, 'segments': transcript.segments}


@router.get('/{project_id}/highlights')
def get_highlights(project_id: str, db: Session = Depends(get_db)):
    project_uuid = _parse_uuid(project_id, 'INVALID_PROJECT_ID', 'project id')
    source = db.execute(select(SourceVideo).where(SourceVideo.project_id == project_uuid).order_by(SourceVideo.created_at.desc())).scalar_one_or_none()
    if source is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Source video not found', code='SOURCE_NOT_FOUND', retryable=False).model_dump())

    highlights = db.execute(select(Highlight).where(Highlight.source_video_id == source.id).order_by(Highlight.created_at.desc())).scalar_one_or_none()
    if highlights is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Highlight scores not found', code='HIGHLIGHTS_NOT_FOUND', retryable=True).model_dump())

    return {'scores': highlights.scores, 'weightsUsed': highlights.weights_used}
