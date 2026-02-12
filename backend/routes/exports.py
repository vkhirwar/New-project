from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.models.db import get_db
from backend.models.project import Edit, Export
from backend.schemas import ApiError
from backend.services.exporter import get_export_preset

router = APIRouter(prefix='/api', tags=['exports'])


class ExportRequest(BaseModel):
    format: str
    burnMusic: bool = False


@router.post('/edits/{edit_id}/export')
def start_export(edit_id: str, payload: ExportRequest, db: Session = Depends(get_db)):
    try:
        edit_uuid = uuid.UUID(edit_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=ApiError(error='Invalid edit id', code='INVALID_EDIT_ID', details=str(exc), retryable=False).model_dump()) from exc

    edit = db.get(Edit, edit_uuid)
    if edit is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Edit not found', code='EDIT_NOT_FOUND', retryable=False).model_dump())

    try:
        preset = get_export_preset(payload.format)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=ApiError(error='Invalid export format', code='INVALID_EXPORT_FORMAT', details=str(exc), retryable=False).model_dump()) from exc

    export = Export(
        edit_id=edit.id,
        format=payload.format,
        s3_key=None,
        status='processing',
        progress=0,
        created_at=datetime.now(timezone.utc),
    )
    db.add(export)
    db.commit()
    db.refresh(export)

    return {
        'exportId': str(export.id),
        'preset': preset,
        'instagramMusicGuidance': (
            "Add this track in Instagram's music picker for better reach. Instagram's algorithm favors native music over burned-in audio."
            if payload.format == 'instagram_reels' and not payload.burnMusic
            else None
        ),
    }


@router.get('/exports/{export_id}')
def get_export_status(export_id: str, db: Session = Depends(get_db)):
    try:
        export_uuid = uuid.UUID(export_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=ApiError(error='Invalid export id', code='INVALID_EXPORT_ID', details=str(exc), retryable=False).model_dump()) from exc

    export = db.get(Export, export_uuid)
    if export is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Export not found', code='EXPORT_NOT_FOUND', retryable=False).model_dump())

    return {
        'id': str(export.id),
        'status': export.status,
        'progress': export.progress,
        'format': export.format,
        'errorMessage': export.error_message,
    }


@router.get('/exports/{export_id}/download')
def download_export(export_id: str, db: Session = Depends(get_db)):
    try:
        export_uuid = uuid.UUID(export_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=ApiError(error='Invalid export id', code='INVALID_EXPORT_ID', details=str(exc), retryable=False).model_dump()) from exc

    export = db.get(Export, export_uuid)
    if export is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Export not found', code='EXPORT_NOT_FOUND', retryable=False).model_dump())
    if export.status != 'completed' or not export.s3_key:
        raise HTTPException(status_code=409, detail=ApiError(error='Export is not ready', code='EXPORT_NOT_READY', retryable=True).model_dump())

    return {'downloadUrl': export.s3_key}
