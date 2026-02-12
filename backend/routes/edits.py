from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.db import get_db
from backend.models.project import Edit, Highlight, Project, SourceVideo, StateTransition, Transcript
from backend.schemas import ApiError, RefinementRequest
from backend.services.edit_engine import build_edit_state
from backend.services.edit_state_validator import validate_edit_state_payload
from backend.services.intent_parser import parse_intent
from backend.services.refinement import apply_refinement
from backend.services.state_transition_logger import log_transition
from backend.utils.sse import publish_progress

router = APIRouter(prefix='/api', tags=['edits'])


class GenerateEditRequest(BaseModel):
    prompt: str = Field(min_length=1)


class GenerateEditResponse(BaseModel):
    jobId: str
    editId: str
    version: int


def _parse_uuid(raw: str, code: str, label: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=ApiError(error=f'Invalid {label}', code=code, details=str(exc), retryable=False).model_dump(),
        ) from exc


def _load_latest_source(project_id: uuid.UUID, db: Session) -> SourceVideo:
    source = db.execute(
        select(SourceVideo).where(SourceVideo.project_id == project_id).order_by(SourceVideo.created_at.desc())
    ).scalar_one_or_none()
    if source is None:
        raise HTTPException(
            status_code=404,
            detail=ApiError(error='Source video not found', code='SOURCE_NOT_FOUND', retryable=False).model_dump(),
        )
    return source


def _next_version(project_id: uuid.UUID, db: Session) -> int:
    current = db.execute(select(func.max(Edit.version)).where(Edit.project_id == project_id)).scalar_one_or_none()
    return int(current or 0) + 1


def _enqueue_job_id() -> str:
    return str(uuid.uuid4())


@router.post('/projects/{project_id}/edit', response_model=GenerateEditResponse)
def generate_edit(project_id: str, payload: GenerateEditRequest, db: Session = Depends(get_db)):
    started = time.perf_counter()
    project_uuid = _parse_uuid(project_id, 'INVALID_PROJECT_ID', 'project id')

    project = db.get(Project, project_uuid)
    if project is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Project not found', code='PROJECT_NOT_FOUND', retryable=False).model_dump())

    source = _load_latest_source(project.id, db)

    transcript = db.execute(
        select(Transcript).where(Transcript.source_video_id == source.id).order_by(Transcript.created_at.desc())
    ).scalar_one_or_none()
    highlights = db.execute(
        select(Highlight).where(Highlight.source_video_id == source.id).order_by(Highlight.created_at.desc())
    ).scalar_one_or_none()

    intent = parse_intent(payload.prompt, is_refinement=False)
    version = _next_version(project.id, db)

    publish_progress(f'edit:{project_id}:progress', {'step': 'editing', 'progress': 20, 'message': 'Selecting clips...'})

    edit_state, validation, candidates = build_edit_state(
        project_id=project_id,
        source_video_id=str(source.id),
        source_duration=float(source.duration),
        transcript_segments=(transcript.segments if transcript else []),
        highlights=(highlights.scores if highlights else []),
        intent=intent,
        version=version,
    )

    if not validation['valid']:
        raise HTTPException(
            status_code=422,
            detail=ApiError(
                error='Unable to produce a valid edit state',
                code='EDIT_VALIDATION_FAILED',
                details='; '.join(validation['errors']),
                retryable=True,
            ).model_dump(),
        )

    edit = Edit(
        project_id=project.id,
        version=version,
        state=edit_state,
        edit_intent=intent,
        created_at=datetime.now(timezone.utc),
    )
    db.add(edit)
    db.flush()

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    log_transition(
        db,
        edit_id=str(edit.id),
        project_id=project_id,
        before_version=None,
        after_version=version,
        edit_intent=intent,
        added_clip_ids=[clip['id'] for clip in edit_state['clips']],
        removed_clip_ids=[],
        modified_clip_ids=[],
        validation_result=validation,
        duration_ms=elapsed_ms,
    )
    db.commit()

    publish_progress(
        f'edit:{edit.id}:progress',
        {'step': 'editing', 'progress': 100, 'message': 'Preview ready', 'status': 'complete', 'editId': str(edit.id)},
    )

    return GenerateEditResponse(jobId=_enqueue_job_id(), editId=str(edit.id), version=version)


@router.get('/edits/{edit_id}')
def get_edit(edit_id: str, db: Session = Depends(get_db)):
    edit_uuid = _parse_uuid(edit_id, 'INVALID_EDIT_ID', 'edit id')
    edit = db.get(Edit, edit_uuid)
    if edit is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Edit not found', code='EDIT_NOT_FOUND', retryable=False).model_dump())
    return edit.state


@router.post('/edits/{edit_id}/refine', response_model=GenerateEditResponse)
def refine_edit(edit_id: str, payload: RefinementRequest, db: Session = Depends(get_db)):
    started = time.perf_counter()
    edit_uuid = _parse_uuid(edit_id, 'INVALID_EDIT_ID', 'edit id')

    current = db.get(Edit, edit_uuid)
    if current is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Edit not found', code='EDIT_NOT_FOUND', retryable=False).model_dump())

    publish_progress(f'edit:{edit_id}:progress', {'step': 'refining', 'progress': 10, 'message': 'Applying requested changes...'})

    source = _load_latest_source(current.project_id, db)
    transcript = db.execute(
        select(Transcript).where(Transcript.source_video_id == source.id).order_by(Transcript.created_at.desc())
    ).scalar_one_or_none()
    highlights = db.execute(
        select(Highlight).where(Highlight.source_video_id == source.id).order_by(Highlight.created_at.desc())
    ).scalar_one_or_none()

    intent = parse_intent(payload.prompt, is_refinement=True)

    _, _, candidates = build_edit_state(
        project_id=str(current.project_id),
        source_video_id=str(source.id),
        source_duration=float(source.duration),
        transcript_segments=(transcript.segments if transcript else []),
        highlights=(highlights.scores if highlights else []),
        intent=intent,
        version=current.version,
    )

    next_state, added, removed, modified = apply_refinement(
        current_state=current.state,
        operation=payload.operation,
        clip_id=payload.clipId,
        extend_by_seconds=payload.extendBySeconds,
        candidates=candidates,
    )

    if payload.operation != 'start_over':
        next_state['id'] = current.state['id']

    version = _next_version(current.project_id, db)
    next_state['version'] = version
    next_state['updatedAt'] = datetime.now(timezone.utc).isoformat()
    next_state['editIntent'] = intent

    valid, errors = validate_edit_state_payload(next_state)
    if not valid:
        raise HTTPException(
            status_code=422,
            detail=ApiError(error='Refinement produced invalid state', code='REFINE_INVALID_STATE', details='; '.join(errors), retryable=True).model_dump(),
        )

    refined = Edit(
        project_id=current.project_id,
        version=version,
        state=next_state,
        edit_intent=intent,
        parent_edit_id=current.id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(refined)
    db.flush()

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    log_transition(
        db,
        edit_id=str(refined.id),
        project_id=str(current.project_id),
        before_version=current.version,
        after_version=version,
        edit_intent=intent,
        added_clip_ids=added,
        removed_clip_ids=removed,
        modified_clip_ids=modified,
        validation_result={'valid': valid, 'errors': errors},
        duration_ms=elapsed_ms,
    )
    db.commit()

    publish_progress(
        f'edit:{refined.id}:progress',
        {
            'step': 'refining',
            'progress': 100,
            'status': 'complete',
            'message': 'Refinement ready',
            'editId': str(refined.id),
            'changed': {'added': added, 'removed': removed, 'modified': modified},
        },
    )

    return GenerateEditResponse(jobId=_enqueue_job_id(), editId=str(refined.id), version=version)


@router.get('/edits/{edit_id}/history')
def get_edit_history(edit_id: str, db: Session = Depends(get_db)):
    seed = db.get(Edit, _parse_uuid(edit_id, 'INVALID_EDIT_ID', 'edit id'))
    if seed is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Edit not found', code='EDIT_NOT_FOUND', retryable=False).model_dump())

    versions = db.execute(select(Edit).where(Edit.project_id == seed.project_id).order_by(Edit.version.desc())).scalars().all()
    return {
        'projectId': str(seed.project_id),
        'versions': [{'editId': str(edit.id), 'version': edit.version, 'createdAt': edit.created_at.isoformat()} for edit in versions],
    }


@router.get('/edits/{edit_id}/version/{version}')
def get_edit_version(edit_id: str, version: int, db: Session = Depends(get_db)):
    seed = db.get(Edit, _parse_uuid(edit_id, 'INVALID_EDIT_ID', 'edit id'))
    if seed is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Edit not found', code='EDIT_NOT_FOUND', retryable=False).model_dump())

    target = db.execute(select(Edit).where(Edit.project_id == seed.project_id, Edit.version == version)).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Version not found', code='EDIT_VERSION_NOT_FOUND', retryable=False).model_dump())
    return target.state


@router.get('/edits/{edit_id}/transitions')
def get_edit_transitions(edit_id: str, db: Session = Depends(get_db)):
    seed = db.get(Edit, _parse_uuid(edit_id, 'INVALID_EDIT_ID', 'edit id'))
    if seed is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Edit not found', code='EDIT_NOT_FOUND', retryable=False).model_dump())

    transitions = db.execute(
        select(StateTransition)
        .where(StateTransition.project_id == str(seed.project_id))
        .order_by(StateTransition.timestamp.desc())
        .limit(10)
    ).scalars().all()

    return {
        'items': [
            {
                'timestamp': t.timestamp.isoformat(),
                'beforeVersion': t.before_version,
                'afterVersion': t.after_version,
                'addedClipIds': t.added_clip_ids,
                'removedClipIds': t.removed_clip_ids,
                'modifiedClipIds': t.modified_clip_ids,
                'validation': t.validation_result,
                'durationMs': t.duration_ms,
            }
            for t in transitions
        ]
    }
