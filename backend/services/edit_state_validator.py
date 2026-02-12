from backend.schemas import EditState


def validate_edit_state_payload(payload: dict) -> tuple[bool, list[str]]:
    errors: list[str] = []

    if not payload.get('id'):
        errors.append('MISSING_EDIT_ID')

    clips = payload.get('clips') or []
    source = payload.get('source')
    if not clips:
        errors.append('NO_CLIPS')
    if not source:
        errors.append('MISSING_SOURCE')

    source_duration = float(source.get('duration', 0)) if source else 0.0
    for clip in clips:
        if clip['sourceStart'] >= clip['sourceEnd']:
            errors.append(f"INVALID_CLIP_RANGE:{clip['id']}")
        if clip['sourceEnd'] > source_duration:
            errors.append(f"CLIP_EXCEEDS_SOURCE:{clip['id']}")
        if 'editStart' not in clip or 'editEnd' not in clip:
            errors.append(f"MISSING_TIMELINE_POS:{clip['id']}")

    sorted_clips = sorted(clips, key=lambda c: c['editStart'])
    for i in range(1, len(sorted_clips)):
        gap = sorted_clips[i]['editStart'] - sorted_clips[i - 1]['editEnd']
        if gap > 0.1:
            errors.append(f"TIMELINE_GAP:{sorted_clips[i - 1]['id']}->{sorted_clips[i]['id']}")
        if gap < -0.1:
            errors.append(f"TIMELINE_OVERLAP:{sorted_clips[i - 1]['id']}->{sorted_clips[i]['id']}")

    computed_duration = sorted_clips[-1]['editEnd'] if sorted_clips else 0
    if abs(computed_duration - float(payload.get('totalDuration', 0))) > 0.5:
        errors.append('DURATION_MISMATCH')

    phases = [clip['phase'] for clip in clips]
    if phases and phases[0] != 'hook':
        errors.append('MISSING_HOOK')
    if phases and phases[-1] != 'payoff':
        errors.append('MISSING_PAYOFF')

    if not errors:
        EditState.model_validate(payload)

    return (len(errors) == 0, errors)
