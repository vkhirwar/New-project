from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import DateTime, ForeignKey, String, Float, Integer, BigInteger, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from backend.models.base import Base


class Project(Base):
    __tablename__ = 'projects'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class SourceVideo(Base):
    __tablename__ = 'source_videos'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('projects.id', ondelete='CASCADE'), nullable=False)
    s3_key: Mapped[str] = mapped_column(String(512), nullable=False)
    duration: Mapped[float] = mapped_column(Float, nullable=False)
    resolution_w: Mapped[int] = mapped_column(Integer, nullable=False)
    resolution_h: Mapped[int] = mapped_column(Integer, nullable=False)
    fps: Mapped[float] = mapped_column(Float, nullable=False)
    codec: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default='uploaded', nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Transcript(Base):
    __tablename__ = 'transcripts'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_video_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('source_videos.id', ondelete='CASCADE'), nullable=False)
    language: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    segments: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Highlight(Base):
    __tablename__ = 'highlights'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_video_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('source_videos.id', ondelete='CASCADE'), nullable=False)
    scores: Mapped[dict] = mapped_column(JSONB, nullable=False)
    weights_used: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Edit(Base):
    __tablename__ = 'edits'
    __table_args__ = (UniqueConstraint('project_id', 'version', name='uq_edits_project_version'),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('projects.id', ondelete='CASCADE'), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    state: Mapped[dict] = mapped_column(JSONB, nullable=False)
    edit_intent: Mapped[dict] = mapped_column(JSONB, nullable=False)
    parent_edit_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey('edits.id'), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class MusicTrack(Base):
    __tablename__ = 'music_tracks'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    artist: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    s3_key: Mapped[str] = mapped_column(String(512), nullable=False)
    duration: Mapped[float] = mapped_column(Float, nullable=False)
    bpm: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    key: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)
    mood: Mapped[Optional[list[str]]] = mapped_column(ARRAY(String(64)), nullable=True)
    energy: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    genre: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    beat_timestamps: Mapped[Optional[list[float]]] = mapped_column(JSONB, nullable=True)
    license_type: Mapped[str] = mapped_column(String(64), default='royalty_free', nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Export(Base):
    __tablename__ = 'exports'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    edit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('edits.id'), nullable=False)
    format: Mapped[str] = mapped_column(String(32), nullable=False)
    s3_key: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    file_size_bytes: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default='pending', nullable=False)
    progress: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class StateTransition(Base):
    __tablename__ = 'state_transitions'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    edit_id: Mapped[str] = mapped_column(String(64), nullable=False)
    project_id: Mapped[str] = mapped_column(String(64), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    before_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    after_version: Mapped[int] = mapped_column(Integer, nullable=False)
    edit_intent: Mapped[dict] = mapped_column(JSONB, nullable=False)
    added_clip_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    removed_clip_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    modified_clip_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    validation_result: Mapped[dict] = mapped_column(JSONB, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)
