from __future__ import annotations


def score_music_fit(track: dict, intent: dict) -> float:
    score = 0.0
    requested_mood = intent.get('music', {}).get('mood')
    if requested_mood and requested_mood in (track.get('mood') or []):
        score += 0.35

    requested_genre = intent.get('music', {}).get('genre')
    if requested_genre and requested_genre == track.get('genre'):
        score += 0.25

    style_energy = intent.get('style', {}).get('energy', 0.5)
    if track.get('energy') is not None:
        score += max(0.0, 0.4 - abs(style_energy - float(track['energy'])))

    return min(1.0, score)


def recommend_tracks(tracks: list[dict], intent: dict) -> list[dict]:
    ranked = sorted(tracks, key=lambda track: score_music_fit(track, intent), reverse=True)
    return ranked[:3]


def detect_beats(audio_path: str) -> list[float]:
    try:
        import librosa  # type: ignore

        y, sr = librosa.load(audio_path)
        _, beats = librosa.beat.beat_track(y=y, sr=sr)
        return [round(float(librosa.frames_to_time(b, sr=sr)), 3) for b in beats]
    except Exception:
        return []
