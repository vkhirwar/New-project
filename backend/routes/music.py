from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.db import get_db
from backend.models.project import MusicTrack
from backend.schemas import ApiError
from backend.services.music_recommender import recommend_tracks

router = APIRouter(prefix='/api/music', tags=['music'])


@router.get('/search')
def search_music(
    mood: str | None = Query(default=None),
    energy: float | None = Query(default=None),
    bpm: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    tracks = db.execute(select(MusicTrack)).scalars().all()
    serialized = [
        {
            'id': str(t.id),
            'name': t.name,
            'artist': t.artist,
            'mood': t.mood or [],
            'energy': t.energy,
            'bpm': t.bpm,
            'genre': t.genre,
            'key': t.key,
            'duration': t.duration,
        }
        for t in tracks
    ]

    intent = {'style': {'energy': energy if energy is not None else 0.5}, 'music': {'mood': mood}}
    ranked = recommend_tracks(serialized, intent)

    if bpm is not None:
        ranked = [r for r in ranked if r.get('bpm') is None or abs(int(r['bpm']) - bpm) <= 15]

    return {'results': ranked}


@router.get('/{track_id}/preview')
def preview_music(track_id: str, db: Session = Depends(get_db)):
    try:
        track_uuid = uuid.UUID(track_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=ApiError(error='Invalid track id', code='INVALID_TRACK_ID', details=str(exc), retryable=False).model_dump()) from exc

    track = db.get(MusicTrack, track_uuid)
    if track is None:
        raise HTTPException(status_code=404, detail=ApiError(error='Track not found', code='MUSIC_NOT_FOUND', retryable=False).model_dump())

    return {
        'id': str(track.id),
        'name': track.name,
        'artist': track.artist,
        'duration': track.duration,
        'previewUrl': f"/api/music/{track_id}/preview",
        'metadata': {
            'bpm': track.bpm,
            'key': track.key,
            'mood': track.mood,
            'energy': track.energy,
            'genre': track.genre,
        },
    }
