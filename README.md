# AI Cinematic Short-Form Video Editor

Production-oriented monorepo for a short-form AI editor.

## Stack

- Frontend: Next.js 14, TypeScript, Tailwind, Framer Motion, Zustand, React Query
- Backend: FastAPI, SQLAlchemy, Celery, Redis, PostgreSQL, S3-compatible storage
- Media: FFmpeg/ffprobe wrappers, transcript + highlight analysis pipeline

## Implemented Phases

- Phase 1 foundation:
  - DB schema migrations (`backend/migrations/0001_init.sql`, `backend/migrations/0002_state_transitions.sql`)
  - Multipart chunk upload with Redis resumable session state (`backend/services/upload.py`)
  - FFmpeg executor guardrail wrapper (`backend/services/ffmpeg_executor.py`)
  - Project/upload APIs and initial frontend upload flow
- Phase 2 analysis:
  - Processing task chain (`probe -> transcode -> transcribe -> analyze -> score`)
  - Transcript + diarization merge service with resilient fallback (`backend/services/transcription.py`)
  - Highlight scoring at 0.5-second granularity (`backend/services/highlight_scorer.py`)
- Phase 3 edit engine:
  - Prompt intent parser with deterministic mappings (`backend/services/intent_parser.py`)
  - Clip selector with anti-repetition rules and shot memory checks (`backend/services/clip_selector.py`)
  - Story sequencing and structure validation/resequence fallback (`backend/services/story_structure.py`)
  - Fidelity validation and canonical state assembly/validation (`backend/services/fidelity_validator.py`, `backend/services/edit_assembler.py`, `backend/services/edit_state_validator.py`)
- Phase 4 refinement:
  - Merge-based refinement operations (`backend/services/refinement.py`)
  - `POST /api/edits/:id/refine` creates a new full EditState version
  - Frontend refinement state machine + `Apply Changes` flow (`frontend/components/editor/RefinementPanel.tsx`)
  - Undo/redo store stack and keyboard shortcuts
- Phase 5 music:
  - Music search and recommendation ranking (`backend/routes/music.py`, `backend/services/music_recommender.py`)
  - Beat timestamp detection helper (`detect_beats`)
- Phase 6 export:
  - Export presets/routes and format constraints (`backend/routes/exports.py`, `backend/services/exporter.py`)
  - Instagram guidance for native music workflow
- Phase 7 polish:
  - Cinematic dark theme + blurred background layer
  - SSE progress streams and reconnect logic
  - Debug panel (Ctrl+Shift+D) with last 10 transitions

## Run

```bash
docker compose up --build
```

- Backend docs: http://localhost:8000/docs
- Frontend: http://localhost:3000

## Tests

Backend unit tests live in `backend/tests`.
Frontend unit tests live in `frontend/tests`.
