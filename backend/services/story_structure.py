from __future__ import annotations

from dataclasses import dataclass

RESOLUTION_LANGUAGE = ['and that\'s', 'so the answer is', 'finally']
BAD_HOOK_PHRASES = ['hey guys', "what's up", 'thanks for watching']


@dataclass
class StoryClip:
    id: str
    score: float
    text: str
    visual_motion: float
    source_start: float


def is_bad_hook_text(text: str) -> bool:
    lowered = text.lower()
    return any(token in lowered for token in BAD_HOOK_PHRASES)


def _pick_hook(sorted_by_score: list[StoryClip], source_duration: float) -> StoryClip:
    top = sorted_by_score[0]
    within_first_40 = top.source_start <= (source_duration * 0.4)

    if within_first_40 and len(sorted_by_score) >= 3:
        alternatives = [c for c in sorted_by_score[1:3] if not is_bad_hook_text(c.text)]
        if alternatives:
            return alternatives[0]

    candidate = next((clip for clip in sorted_by_score if not is_bad_hook_text(clip.text)), None)
    return candidate or top


def _pick_payoff(candidates: list[StoryClip], top3_ids: set[str]) -> StoryClip:
    resolution = [c for c in candidates if any(token in c.text.lower() for token in RESOLUTION_LANGUAGE)]
    if resolution:
        return sorted(resolution, key=lambda c: c.score, reverse=True)[0]

    top3 = [c for c in candidates if c.id in top3_ids]
    if top3:
        return sorted(top3, key=lambda c: c.score, reverse=True)[0]

    return sorted(candidates, key=lambda c: c.score, reverse=True)[0]


def _validate_structure(phased: list[dict], full_scores: dict[str, float], top3_ids: set[str]) -> bool:
    if not phased:
        return False
    if phased[0]['phase'] != 'hook':
        return False
    if phased[-1]['phase'] != 'payoff':
        return False

    build_scores = [full_scores[c['id']] for c in phased if c['phase'] == 'build']
    if any(build_scores[i + 1] < build_scores[i] for i in range(len(build_scores) - 1)):
        return False

    if phased[-1]['id'] not in top3_ids:
        return False

    return True


def sequence_story(clips: list[StoryClip], source_duration: float, max_resequence_attempts: int = 3) -> tuple[list[dict], bool]:
    if len(clips) < 2:
        return ([], False)

    sorted_by_score = sorted(clips, key=lambda c: c.score, reverse=True)
    top3_ids = {c.id for c in sorted_by_score[:3]}
    score_map = {c.id: c.score for c in clips}

    for _ in range(max_resequence_attempts):
        hook = _pick_hook(sorted_by_score, source_duration)
        remaining = [clip for clip in clips if clip.id != hook.id]
        payoff = _pick_payoff(remaining, top3_ids)

        build_pool = [clip for clip in remaining if clip.id != payoff.id]
        build = sorted(build_pool, key=lambda c: c.score)

        phased = [{'id': hook.id, 'phase': 'hook'}]
        phased.extend({'id': clip.id, 'phase': 'build'} for clip in build)
        phased.append({'id': payoff.id, 'phase': 'payoff'})

        if _validate_structure(phased, score_map, top3_ids):
            return (phased, True)

        # re-sequence only: rotate build order for retry
        if build:
            rotated = build[1:] + build[:1]
            clips = [hook] + rotated + [payoff]

    fallback = [{'id': clip.id, 'phase': 'build'} for clip in sorted_by_score]
    fallback[0]['phase'] = 'hook'
    fallback[-1]['phase'] = 'payoff'
    return (fallback, False)
