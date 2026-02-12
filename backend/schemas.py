from __future__ import annotations

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class ApiError(BaseModel):
    error: str
    code: str
    details: str | None = None
    retryable: bool


class ClipFingerprint(BaseModel):
    visualEmbedding: list[float]
    audioProfile: Literal['speech', 'music', 'ambient', 'silence']
    shotScale: Literal['extreme_wide', 'wide', 'medium', 'close_up', 'extreme_close_up']
    motionType: Literal['static', 'pan', 'tilt', 'handheld', 'tracking', 'zoom']
    dominantColor: tuple[int, int, int]
    speakerId: str | None = None
    setting: str


class EditClip(BaseModel):
    id: str
    sourceStart: float
    sourceEnd: float
    editStart: float
    editEnd: float
    fingerprint: ClipFingerprint
    transcriptSegmentIds: list[str]
    highlightScore: float
    phase: Literal['hook', 'build', 'payoff']
    transcript: str | None = None


class Transition(BaseModel):
    id: str
    type: Literal['cut', 'crossfade', 'dip_to_black']
    duration: float
    fromClipId: str
    toClipId: str


class EditIntent(BaseModel):
    model_config = ConfigDict(extra='forbid')

    targetDuration: dict
    contentFocus: dict
    style: dict
    structure: dict
    music: dict
    refinement: dict
    rawPrompt: str
    confidence: float
    ambiguities: list[str]


class EditState(BaseModel):
    id: str
    version: int
    projectId: str
    createdAt: datetime
    updatedAt: datetime
    source: dict
    clips: list[EditClip]
    transitions: list[Transition]
    totalDuration: float
    audio: dict
    editIntent: EditIntent
    highlightScores: list[float]
    structureValidation: dict
    export: dict | None = None


class RefinementRequest(BaseModel):
    prompt: str
    operation: Literal[
        'free_text',
        'more_energy',
        'slower_cinematic',
        'tighter_punchier',
        'different_opening',
        'better_ending',
        'remove_clip',
        'swap_clip',
        'extend_clip',
        'start_over',
    ] = 'free_text'
    clipId: str | None = None
    extendBySeconds: float | None = Field(default=None, ge=0, le=10)
