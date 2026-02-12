from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ClipCandidate:
    id: str
    start: float
    end: float
    score: float
    speaker: str | None
    shot_scale: str
    setting: str
    motion_type: str
    visual_embedding: list[float]
    transcript: str


@dataclass
class PacingConfig:
    min_seconds: float
    max_seconds: float


PACE_PRESETS = {
    'fast': PacingConfig(min_seconds=1.5, max_seconds=3.0),
    'medium': PacingConfig(min_seconds=3.0, max_seconds=6.0),
    'slow': PacingConfig(min_seconds=6.0, max_seconds=12.0),
    'dynamic': PacingConfig(min_seconds=2.5, max_seconds=7.0),
}


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = sum(x * x for x in a) ** 0.5
    mag_b = sum(y * y for y in b) ** 0.5
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


def _duration_for_index(index: int, total: int, pace: PacingConfig) -> float:
    if total <= 1:
        return pace.max_seconds
    ratio = index / (total - 1)
    # ease-in-ease-out approximation
    eased = ratio * ratio * (3 - 2 * ratio)
    return pace.min_seconds + (pace.max_seconds - pace.min_seconds) * (1.0 - abs(0.5 - eased) * 1.3)


def _violates_hard_repetition(previous: ClipCandidate, candidate: ClipCandidate) -> bool:
    return (
        previous.speaker == candidate.speaker
        and previous.shot_scale == candidate.shot_scale
        and previous.setting == candidate.setting
    )


def _location_limit(duration_target: float) -> int:
    return 2 if duration_target < 60 else 3


def select_clips(
    candidates: list[ClipCandidate],
    *,
    target_seconds: float,
    pacing: str,
    include_keywords: list[str],
    exclude_keywords: list[str],
) -> list[ClipCandidate]:
    if not candidates:
        return []

    pace = PACE_PRESETS.get(pacing, PACE_PRESETS['medium'])

    filtered = []
    for c in candidates:
        text = c.transcript.lower()
        if include_keywords and not all(k.lower() in text for k in include_keywords):
            continue
        if any(k.lower() in text for k in exclude_keywords):
            continue
        filtered.append(c)

    if not filtered:
        # self-heal rule: relax by 50% and retry once
        filtered = [c for c in candidates if not any(k.lower() in c.transcript.lower() for k in exclude_keywords)]

    if not filtered:
        return []

    sorted_candidates = sorted(filtered, key=lambda c: c.score, reverse=True)
    selected: list[ClipCandidate] = []
    shot_memory: list[ClipCandidate] = []
    setting_counts: dict[str, int] = {}

    duration = 0.0
    idx = 0
    while duration < target_seconds and idx < len(sorted_candidates) * 3:
        candidate = sorted_candidates[idx % len(sorted_candidates)]

        if shot_memory:
            prev = shot_memory[-1]
            if cosine_similarity(prev.visual_embedding, candidate.visual_embedding) > 0.85:
                idx += 1
                continue
            if _violates_hard_repetition(prev, candidate):
                idx += 1
                continue

        location_limit = _location_limit(target_seconds)
        if setting_counts.get(candidate.setting, 0) >= location_limit:
            idx += 1
            continue

        selected.append(candidate)
        shot_memory.append(candidate)
        setting_counts[candidate.setting] = setting_counts.get(candidate.setting, 0) + 1

        duration += _duration_for_index(len(selected) - 1, max(2, int(target_seconds // 4)), pace)
        idx += 1

    # enforce minimum two clips
    if len(selected) < 2 and len(sorted_candidates) >= 2:
        selected = sorted_candidates[:2]

    return selected
