from __future__ import annotations

import re

RESOLUTION_HINTS = ['and that\'s', 'so the answer is', 'finally']


def _duration_from_prompt(prompt: str) -> dict:
    lowered = prompt.lower()
    if '30 seconds' in lowered or 'half a minute' in lowered:
        return {'min': 27, 'max': 33, 'priority': 'strict'}
    if 'short' in lowered or 'quick' in lowered:
        return {'min': 15, 'max': 30, 'priority': 'flexible'}

    seconds_match = re.search(r'(\d{1,3})\s*(seconds|second|sec|s)\b', lowered)
    if seconds_match:
        seconds = int(seconds_match.group(1))
        return {'min': max(1, seconds - 3), 'max': seconds + 3, 'priority': 'strict'}

    return {'min': 20, 'max': 45, 'priority': 'flexible'}


def _style_from_prompt(prompt: str) -> dict:
    lowered = prompt.lower()
    pacing = 'medium'
    energy = 0.5
    cinematic = 0.4

    if any(t in lowered for t in ['fast', 'energetic', 'hype']):
        pacing = 'fast'
        energy = 0.8
    if any(t in lowered for t in ['slow', 'cinematic', 'chill']):
        pacing = 'slow'
        cinematic = 0.8
        energy = min(energy, 0.45)

    return {
        'pacing': pacing,
        'energy': energy,
        'cinematicLevel': cinematic,
        'humor': any(t in lowered for t in ['funny', 'humor', 'comedy']),
        'tension': any(t in lowered for t in ['dramatic', 'intense']),
    }


def _topic_from_prompt(prompt: str) -> list[str]:
    lowered = prompt.lower()
    matches = re.findall(r'about\s+([a-z0-9\s\-]{2,40})', lowered)
    return [match.strip() for match in matches if match.strip()]


def _timestamps_from_prompt(prompt: str) -> tuple[list[list[float]], list[list[float]]]:
    include: list[list[float]] = []
    exclude: list[list[float]] = []
    lowered = prompt.lower()

    for start, end in re.findall(r'include\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)', lowered):
        include.append([float(start), float(end)])

    for start, end in re.findall(r'exclude\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)', lowered):
        exclude.append([float(start), float(end)])

    if 'skip the intro' in lowered:
        exclude.append([0.0, 8.0])

    return include, exclude


def parse_intent(prompt: str, is_refinement: bool = False) -> dict:
    lowered = prompt.lower()
    include_ts, exclude_ts = _timestamps_from_prompt(prompt)
    style = _style_from_prompt(prompt)

    return {
        'targetDuration': _duration_from_prompt(prompt),
        'contentFocus': {
            'topics': _topic_from_prompt(prompt),
            'speakers': ['all'],
            'sentiment': 'dramatic' if style['tension'] else 'any',
            'includeKeywords': re.findall(r'include keyword\s+"([^"]+)"', prompt, flags=re.IGNORECASE),
            'excludeKeywords': re.findall(r'exclude keyword\s+"([^"]+)"', prompt, flags=re.IGNORECASE),
        },
        'style': style,
        'structure': {
            'hookType': 'visual' if 'start with visual' in lowered else ('question' if 'start with question' in lowered else 'auto'),
            'forceChronological': 'chronological' in lowered,
            'includeTimestamps': include_ts,
            'excludeTimestamps': exclude_ts,
        },
        'music': {
            'requested': ('add music' in lowered or 'with music' in lowered) and 'no music' not in lowered,
            'genre': None,
            'mood': None,
            'beatSync': 'no beat sync' not in lowered,
        },
        'refinement': {
            'isRefinement': is_refinement,
            'preserveClipIds': [],
            'removeClipIds': [],
            'adjustments': [prompt] if is_refinement else [],
        },
        'rawPrompt': prompt,
        'confidence': 0.85,
        'ambiguities': [],
    }
