from __future__ import annotations

from dataclasses import dataclass

DEFAULT_WEIGHTS = {
    'speech_energy': 0.20,
    'transcript_saliency': 0.25,
    'speaking_rate_delta': 0.10,
    'visual_motion': 0.15,
    'face_emotion': 0.15,
    'pause_preceding': 0.05,
    'keyword_triggers': 0.10,
}

KEYWORD_TRIGGERS = {
    'secret',
    'mistake',
    'never',
    'always',
    'insane',
    'beautiful',
    'watch this',
    "here's why",
}


@dataclass
class SignalVector:
    timestamp: float
    speech_energy: float
    transcript_saliency: float
    speaking_rate_delta: float
    visual_motion: float
    face_emotion: float
    pause_preceding: float
    keyword_triggers: float


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def keyword_score(text: str) -> float:
    lowered = text.lower()
    hits = sum(1 for trigger in KEYWORD_TRIGGERS if trigger in lowered)
    return clamp(hits / 2)


def compute_scores(
    signals: list[SignalVector],
    *,
    weights: dict[str, float] | None = None,
) -> list[dict]:
    if not signals:
        return []

    weights = weights or DEFAULT_WEIGHTS
    results: list[dict] = []
    for signal in signals:
        score = (
            signal.speech_energy * weights['speech_energy']
            + signal.transcript_saliency * weights['transcript_saliency']
            + signal.speaking_rate_delta * weights['speaking_rate_delta']
            + signal.visual_motion * weights['visual_motion']
            + signal.face_emotion * weights['face_emotion']
            + signal.pause_preceding * weights['pause_preceding']
            + signal.keyword_triggers * weights['keyword_triggers']
        )

        timestamp = round(signal.timestamp * 2) / 2
        results.append({'timestamp': timestamp, 'score': clamp(score)})

    return results


def signals_from_transcript_windows(
    windows: list[dict],
    *,
    max_energy: float,
    max_motion: float,
) -> list[SignalVector]:
    output: list[SignalVector] = []
    for w in windows:
        output.append(
            SignalVector(
                timestamp=float(w['timestamp']),
                speech_energy=clamp(float(w.get('speech_energy', 0)) / max(1e-6, max_energy)),
                transcript_saliency=clamp(float(w.get('transcript_saliency', 0))),
                speaking_rate_delta=clamp(float(w.get('speaking_rate_delta', 0))),
                visual_motion=clamp(float(w.get('visual_motion', 0)) / max(1e-6, max_motion)),
                face_emotion=clamp(float(w.get('face_emotion', 0))),
                pause_preceding=clamp(float(w.get('pause_preceding', 0))),
                keyword_triggers=keyword_score(str(w.get('text', ''))),
            )
        )
    return output
