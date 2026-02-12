CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE projects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL,
  name VARCHAR(255) NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE source_videos (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  s3_key VARCHAR(512) NOT NULL,
  duration FLOAT NOT NULL,
  resolution_w INT NOT NULL,
  resolution_h INT NOT NULL,
  fps FLOAT NOT NULL,
  codec VARCHAR(64),
  file_size_bytes BIGINT NOT NULL,
  status VARCHAR(32) DEFAULT 'uploaded',
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE transcripts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  source_video_id UUID NOT NULL REFERENCES source_videos(id) ON DELETE CASCADE,
  language VARCHAR(16),
  segments JSONB NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE highlights (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  source_video_id UUID NOT NULL REFERENCES source_videos(id) ON DELETE CASCADE,
  scores JSONB NOT NULL,
  weights_used JSONB NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE edits (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  version INT NOT NULL DEFAULT 1,
  state JSONB NOT NULL,
  edit_intent JSONB NOT NULL,
  parent_edit_id UUID REFERENCES edits(id),
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(project_id, version)
);

CREATE TABLE music_tracks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(255) NOT NULL,
  artist VARCHAR(255),
  s3_key VARCHAR(512) NOT NULL,
  duration FLOAT NOT NULL,
  bpm INT,
  key VARCHAR(8),
  mood VARCHAR(64)[],
  energy FLOAT,
  genre VARCHAR(64),
  beat_timestamps JSONB,
  license_type VARCHAR(64) NOT NULL DEFAULT 'royalty_free',
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE exports (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  edit_id UUID NOT NULL REFERENCES edits(id),
  format VARCHAR(32) NOT NULL,
  s3_key VARCHAR(512),
  file_size_bytes BIGINT,
  status VARCHAR(32) DEFAULT 'pending',
  progress FLOAT DEFAULT 0,
  error_message TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  completed_at TIMESTAMPTZ
);

CREATE INDEX idx_source_videos_project ON source_videos(project_id);
CREATE INDEX idx_edits_project_version ON edits(project_id, version DESC);
CREATE INDEX idx_exports_edit ON exports(edit_id);
CREATE INDEX idx_music_mood ON music_tracks USING GIN(mood);
