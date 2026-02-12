from __future__ import annotations

import uuid

from backend.services.clip_selector import ClipCandidate, select_clips
from backend.services.story_structure import StoryClip, sequence_story
from backend.services.fidelity_validator import validate_fidelity
from backend.services.edit_assembler import assemble_edit_state
from backend.services.edit_state_validator import validate_edit_state_payload


def _build_candidates(transcript_segments: list[dict], highlights: list[dict], source_duration: float) -> list[dict]:
    if not transcript_segments:
        transcript_segments = [
            {'id': 'segment_1', 'text': 'Auto generated transcript.', 'start': 0.0, 'end': min(source_duration, 3.0), 'speaker': 'speaker_1'}
        ]

    if not highlights:
        highlights = [{'timestamp': i * 0.5, 'score': 0.55 + min(0.4, i * 0.01)} for i in range(max(2, int(source_duration / 2)))]

    candidates: list[dict] = []
    for index, segment in enumerate(transcript_segments):
        h = highlights[min(index, len(highlights) - 1)]
        candidates.append(
            {
                'id': str(uuid.uuid4()),
                'sourceStart': float(segment['start']),
                'sourceEnd': float(max(segment['end'], segment['start'] + 1.5)),
                'highlightScore': float(h['score']),
                'transcript': str(segment.get('text', '')),
                'transcriptSegmentIds': [str(segment.get('id', f'segment_{index+1}'))],
                'fingerprint': {
                    'visualEmbedding': [0.1 * ((index % 5) + 1), 0.2 * ((index % 7) + 1), 0.3 * ((index % 3) + 1)],
                    'audioProfile': 'speech',
                    'shotScale': ['wide', 'medium', 'close_up'][index % 3],
                    'motionType': ['static', 'pan', 'tracking'][index % 3],
                    'dominantColor': [20 + (index % 80), 40 + (index % 50), 60 + (index % 30)],
                    'speakerId': segment.get('speaker', f'speaker_{(index % 2)+1}'),
                    'setting': f'setting_{(index % 4) + 1}',
                },
            }
        )

    return candidates


def build_edit_state(
    *,
    project_id: str,
    source_video_id: str,
    source_duration: float,
    transcript_segments: list[dict],
    highlights: list[dict],
    intent: dict,
    version: int,
) -> tuple[dict, dict, list[dict]]:
    candidates = _build_candidates(transcript_segments, highlights, source_duration)

    selected = select_clips(
        [
            ClipCandidate(
                id=c['id'],
                start=c['sourceStart'],
                end=c['sourceEnd'],
                score=c['highlightScore'],
                speaker=c['fingerprint'].get('speakerId'),
                shot_scale=c['fingerprint']['shotScale'],
                setting=c['fingerprint']['setting'],
                motion_type=c['fingerprint']['motionType'],
                visual_embedding=c['fingerprint']['visualEmbedding'],
                transcript=c['transcript'],
            )
            for c in candidates
        ],
        target_seconds=float(intent['targetDuration']['max']),
        pacing=intent['style'].get('pacing', 'medium'),
        include_keywords=intent['contentFocus'].get('includeKeywords', []),
        exclude_keywords=intent['contentFocus'].get('excludeKeywords', []),
    )

    if not selected:
        return ({}, {'valid': False, 'errors': ['NO_CLIPS_AFTER_SELECTION']}, candidates)

    selected_map = {c['id']: c for c in candidates if c['id'] in {s.id for s in selected}}
    story_input = [
        StoryClip(
            id=s.id,
            score=s.score,
            text=s.transcript,
            visual_motion=0.7 if s.motion_type != 'static' else 0.4,
            source_start=s.start,
        )
        for s in selected
    ]
    sequence, structure_valid = sequence_story(story_input, source_duration)

    phased = []
    for entry in sequence:
        clip = dict(selected_map[entry['id']])
        clip['phase'] = entry['phase']
        phased.append(clip)

    edit_state = assemble_edit_state(
        project_id,
        source_video_id,
        phased,
        intent,
        version,
        structure_valid=structure_valid,
        fidelity_pass=True,
    )

    fidelity_ok, fidelity_errors = validate_fidelity(edit_state)
    edit_state['structureValidation']['fidelityPass'] = fidelity_ok

    valid_state, state_errors = validate_edit_state_payload(edit_state)
    validation = {
        'valid': valid_state and fidelity_ok,
        'errors': [*state_errors, *fidelity_errors],
    }

    return (edit_state, validation, candidates)
