from __future__ import annotations

EXPORT_PRESETS = {
    'instagram_reels': {'width': 1080, 'height': 1920, 'codec': 'libx264', 'audio_codec': 'aac', 'max_size_mb': 100, 'max_duration_s': 180},
    'tiktok': {'width': 1080, 'height': 1920, 'codec': 'libx264', 'audio_codec': 'aac', 'max_size_mb': 100, 'max_duration_s': 180},
    'youtube_shorts': {'width': 1080, 'height': 1920, 'codec': 'libx264', 'audio_codec': 'aac', 'max_size_mb': 100, 'max_duration_s': 60},
    'mp4_1080p': {'width': 1920, 'height': 1080, 'codec': 'libx264', 'audio_codec': 'aac'},
    'mp4_4k': {'width': 3840, 'height': 2160, 'codec': 'libx264', 'audio_codec': 'aac'},
}


def get_export_preset(format_name: str) -> dict:
    if format_name not in EXPORT_PRESETS:
        raise ValueError(f'Unsupported export format: {format_name}')
    return EXPORT_PRESETS[format_name]


def dynamic_video_bitrate(max_size_mb: int, duration_seconds: float) -> str:
    duration = max(1.0, duration_seconds)
    total_bits = max_size_mb * 1024 * 1024 * 8
    target_video_bits = int(total_bits * 0.9)
    return f'{int(target_video_bits / duration)}'


def build_export_ffmpeg_args(input_path: str, output_path: str, preset: dict, duration_seconds: float) -> list[str]:
    args = [
        'ffmpeg',
        '-y',
        '-i',
        input_path,
        '-vf',
        f"scale={preset['width']}:{preset['height']}",
        '-c:v',
        preset['codec'],
        '-profile:v',
        'high',
        '-c:a',
        preset['audio_codec'],
        '-ar',
        '48000',
    ]

    if 'max_size_mb' in preset:
        bitrate = dynamic_video_bitrate(int(preset['max_size_mb']), duration_seconds)
        args.extend(['-b:v', bitrate])

    args.append(output_path)
    return args
