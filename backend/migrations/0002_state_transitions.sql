CREATE TABLE state_transitions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  edit_id VARCHAR(64) NOT NULL,
  project_id VARCHAR(64) NOT NULL,
  timestamp TIMESTAMPTZ DEFAULT NOW(),
  before_version INT,
  after_version INT NOT NULL,
  edit_intent JSONB NOT NULL,
  added_clip_ids JSONB NOT NULL,
  removed_clip_ids JSONB NOT NULL,
  modified_clip_ids JSONB NOT NULL,
  validation_result JSONB NOT NULL,
  duration_ms INT NOT NULL
);

CREATE INDEX idx_state_transitions_project_time ON state_transitions(project_id, timestamp DESC);
