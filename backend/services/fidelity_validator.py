from __future__ import annotations


def _clip_texts(edit_state: dict) -> str:
    return ' '.join(str(clip.get('transcript', '')) for clip in edit_state.get('clips', [])).lower()


def validate_fidelity(edit_state: dict) -> tuple[bool, list[str]]:
    errors: list[str] = []

    intent = edit_state['editIntent']
    duration = float(edit_state['totalDuration'])
    target = intent['targetDuration']

    if target['priority'] == 'strict' and (duration < float(target['min']) or duration > float(target['max'])):
        errors.append('STRICT_DURATION_MISMATCH')

    blob = _clip_texts(edit_state)

    for keyword in intent['contentFocus'].get('includeKeywords', []):
        if keyword.lower() not in blob:
            errors.append(f'MISSING_INCLUDE_KEYWORD:{keyword}')

    for keyword in intent['contentFocus'].get('excludeKeywords', []):
        if keyword.lower() in blob:
            errors.append(f'FOUND_EXCLUDE_KEYWORD:{keyword}')

    structure = intent.get('structure', {})
    include_ranges = structure.get('includeTimestamps', [])
    if include_ranges:
        for start, end in include_ranges:
            represented = any(
                clip['sourceStart'] <= float(end) and clip['sourceEnd'] >= float(start)
                for clip in edit_state.get('clips', [])
            )
            if not represented:
                errors.append(f'MISSING_INCLUDED_RANGE:{start}-{end}')

    return (len(errors) == 0, errors)
