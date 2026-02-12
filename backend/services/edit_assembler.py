from __future__ import annotations

from datetime import datetime, timezone


def assemble_edit_state(project_id: str, source_video_id: str, clips: list[dict], edit_intent: dict, version: int, *, structure_valid: bool, fidelity_pass: bool) -> dict:
    now = datetime.now(timezone.utc).isoformat()

    timeline: list[dict] = []
    cursor = 0.0
    for index, clip in enumerate(clips):
        clip_duration = float(clip['sourceEnd']) - float(clip['sourceStart'])
        edit_start = round(cursor, 3)
        edit_end = round(cursor + clip_duration, 3)
        cursor = edit_end

        timeline.append(
            {
                'id': clip['id'],
                'sourceStart': round(float(clip['sourceStart']), 3),
                'sourceEnd': round(float(clip['sourceEnd']), 3),
                'editStart': edit_start,
                'editEnd': edit_end,
                'fingerprint': clip['fingerprint'],
                'transcriptSegmentIds': clip.get('transcriptSegmentIds', []),
                'highlightScore': round(float(clip['highlightScore']), 4),
                'phase': clip['phase'],
                'transcript': clip.get('transcript', ''),
            }
        )

    transitions: list[dict] = []
    for i in range(1, len(timeline)):
        transitions.append(
            {
                'id': f'transition_{i}',
                'type': 'cut',
                'duration': 0.0,
                'fromClipId': timeline[i - 1]['id'],
                'toClipId': timeline[i]['id'],
            }
        )

    return {
        'id': f'{project_id}:{version}',
        'version': version,
        'projectId': project_id,
        'createdAt': now,
        'updatedAt': now,
        'source': {
            'videoId': source_video_id,
            'duration': max((float(c['sourceEnd']) for c in clips), default=0.0),
            'resolution': {'width': 1920, 'height': 1080},
            'fps': 30.0,
            'hasAudio': True,
        },
        'clips': timeline,
        'transitions': transitions,
        'totalDuration': round(cursor, 3),
        'audio': {'sourceVolume': 1.0},
        'editIntent': edit_intent,
        'highlightScores': [clip['highlightScore'] for clip in timeline],
        'structureValidation': {
            'hookValid': bool(timeline and timeline[0]['phase'] == 'hook'),
            'buildEscalates': _build_escalates(timeline),
            'payoffStrong': bool(timeline and timeline[-1]['phase'] == 'payoff'),
            'diversityPass': _diversity_pass(timeline),
            'fidelityPass': fidelity_pass,
            'structurePass': structure_valid,
        },
    }


def _build_escalates(clips: list[dict]) -> bool:
    build_scores = [c['highlightScore'] for c in clips if c['phase'] == 'build']
    return all(build_scores[i + 1] >= build_scores[i] for i in range(len(build_scores) - 1))


def _diversity_pass(clips: list[dict]) -> bool:
    for i in range(1, len(clips)):
        prev = clips[i - 1]['fingerprint']
        cur = clips[i]['fingerprint']
        same_three = (
            prev.get('speakerId') == cur.get('speakerId')
            and prev.get('shotScale') == cur.get('shotScale')
            and prev.get('setting') == cur.get('setting')
        )
        if same_three:
            return False
    return True
