from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from threading import Lock

_STORE_PATH = os.getenv('LOCAL_STORE_PATH', '/tmp/editor-local-store.json')
_LOCK = Lock()


def _load() -> dict:
    if not os.path.exists(_STORE_PATH):
        return {'projects': {}}
    with open(_STORE_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def _save(data: dict) -> None:
    os.makedirs(os.path.dirname(_STORE_PATH), exist_ok=True)
    with open(_STORE_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f)


def create_project(user_id: str, name: str) -> dict:
    with _LOCK:
        data = _load()
        project_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()
        project = {
            'id': project_id,
            'userId': user_id,
            'name': name,
            'createdAt': created_at,
            'sourceVideo': None,
            'latestEdit': None,
        }
        data['projects'][project_id] = project
        _save(data)
        return project


def get_project(project_id: str) -> dict | None:
    with _LOCK:
        data = _load()
        return data['projects'].get(project_id)


def delete_project(project_id: str) -> bool:
    with _LOCK:
        data = _load()
        if project_id not in data['projects']:
            return False
        del data['projects'][project_id]
        _save(data)
        return True


def upsert_source_video(
    project_id: str,
    source_video_id: str,
    status: str,
    duration: float,
    resolution_w: int,
    resolution_h: int,
) -> dict | None:
    with _LOCK:
        data = _load()
        project = data['projects'].get(project_id)
        if project is None:
            return None

        project['sourceVideo'] = {
            'id': source_video_id,
            'status': status,
            'duration': duration,
            'resolution': {'width': resolution_w, 'height': resolution_h},
        }
        _save(data)
        return project
