from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from backend.models.project import StateTransition


def log_transition(
    db: Session,
    *,
    edit_id: str,
    project_id: str,
    before_version: int | None,
    after_version: int,
    edit_intent: dict,
    added_clip_ids: list[str],
    removed_clip_ids: list[str],
    modified_clip_ids: list[str],
    validation_result: dict,
    duration_ms: int,
) -> None:
    transition = StateTransition(
        edit_id=edit_id,
        project_id=project_id,
        timestamp=datetime.now(timezone.utc),
        before_version=before_version,
        after_version=after_version,
        edit_intent=edit_intent,
        added_clip_ids=added_clip_ids,
        removed_clip_ids=removed_clip_ids,
        modified_clip_ids=modified_clip_ids,
        validation_result=validation_result,
        duration_ms=duration_ms,
    )
    db.add(transition)
