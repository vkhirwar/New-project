from __future__ import annotations

from copy import deepcopy


def _recompute_timeline(state: dict) -> None:
    cursor = 0.0
    for clip in state['clips']:
        duration = clip['sourceEnd'] - clip['sourceStart']
        clip['editStart'] = round(cursor, 3)
        clip['editEnd'] = round(cursor + duration, 3)
        cursor = clip['editEnd']
    state['totalDuration'] = round(cursor, 3)


def _replace_clip(state: dict, clip_id: str, replacement: dict) -> bool:
    for i, clip in enumerate(state['clips']):
        if clip['id'] == clip_id:
            replacement = deepcopy(replacement)
            replacement['phase'] = clip['phase']
            state['clips'][i] = replacement
            return True
    return False


def _next_best_candidate(candidates: list[dict], used_ids: set[str]) -> dict | None:
    for c in sorted(candidates, key=lambda x: x['highlightScore'], reverse=True):
        if c['id'] not in used_ids:
            return deepcopy(c)
    return None


def apply_refinement(current_state: dict, operation: str, clip_id: str | None, extend_by_seconds: float | None, candidates: list[dict]) -> tuple[dict, list[str], list[str], list[str]]:
    next_state = deepcopy(current_state)
    removed: list[str] = []
    added: list[str] = []
    modified: list[str] = []

    used_ids = {c['id'] for c in next_state['clips']}

    if operation == 'more_energy':
        sorted_low = sorted(next_state['clips'], key=lambda c: c['highlightScore'])
        if sorted_low:
            target = sorted_low[0]
            replacement = _next_best_candidate(candidates, used_ids)
            if replacement is not None:
                removed.append(target['id'])
                added.append(replacement['id'])
                _replace_clip(next_state, target['id'], replacement)

    elif operation == 'slower_cinematic':
        for clip in next_state['clips']:
            length = clip['sourceEnd'] - clip['sourceStart']
            growth = min(length * 0.3, 1.5)
            clip['sourceEnd'] = round(clip['sourceEnd'] + growth, 3)
            modified.append(clip['id'])

    elif operation == 'tighter_punchier':
        scores = [c['highlightScore'] for c in next_state['clips']]
        median = sorted(scores)[len(scores) // 2] if scores else 0
        kept = [c for c in next_state['clips'] if c['highlightScore'] >= median]
        removed.extend([c['id'] for c in next_state['clips'] if c['highlightScore'] < median])
        next_state['clips'] = kept if len(kept) >= 2 else next_state['clips'][:2]

    elif operation == 'different_opening':
        hook = next_state['clips'][0]
        replacement = _next_best_candidate(candidates, used_ids)
        if replacement is not None:
            removed.append(hook['id'])
            added.append(replacement['id'])
            _replace_clip(next_state, hook['id'], replacement)

    elif operation == 'better_ending':
        payoff = next_state['clips'][-1]
        replacement = _next_best_candidate(candidates, used_ids)
        if replacement is not None:
            removed.append(payoff['id'])
            added.append(replacement['id'])
            _replace_clip(next_state, payoff['id'], replacement)

    elif operation == 'remove_clip' and clip_id:
        before = len(next_state['clips'])
        next_state['clips'] = [c for c in next_state['clips'] if c['id'] != clip_id]
        if len(next_state['clips']) < before:
            removed.append(clip_id)
        if len(next_state['clips']) < 2:
            replacement = _next_best_candidate(candidates, {c['id'] for c in next_state['clips']})
            if replacement is not None:
                next_state['clips'].append(replacement)
                added.append(replacement['id'])

    elif operation == 'swap_clip' and clip_id:
        replacement = _next_best_candidate(candidates, used_ids)
        if replacement is not None and _replace_clip(next_state, clip_id, replacement):
            removed.append(clip_id)
            added.append(replacement['id'])

    elif operation == 'extend_clip' and clip_id:
        for clip in next_state['clips']:
            if clip['id'] == clip_id:
                extra = extend_by_seconds if extend_by_seconds is not None else 0.5
                clip['sourceEnd'] = round(clip['sourceEnd'] + min(extra, 2.0), 3)
                modified.append(clip_id)
                break

    elif operation == 'start_over':
        picks = sorted(candidates, key=lambda c: c['highlightScore'], reverse=True)[: max(2, len(next_state['clips']))]
        next_state['clips'] = deepcopy(picks)
        removed.extend(list(used_ids))
        added.extend([c['id'] for c in picks])

    _recompute_timeline(next_state)
    return next_state, added, removed, modified
