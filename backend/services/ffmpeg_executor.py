from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from backend.utils.assertions import require
from backend.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class FFmpegResult:
    success: bool
    output_path: str | None
    error_code: str | None
    stderr: str | None
    attempted_fix: bool = False


class FFmpegExecutor:
    def __init__(self, timeout_seconds: int = 300) -> None:
        self.timeout_seconds = timeout_seconds
        require(shutil.which('ffmpeg') is not None, 'ffmpeg binary is not available in PATH')
        require(shutil.which('ffprobe') is not None, 'ffprobe binary is not available in PATH')

    def run(self, args: list[str], expected_duration: float | None = None) -> FFmpegResult:
        require(args and args[0] == 'ffmpeg', 'ffmpeg command must start with ffmpeg')
        output_path = args[-1]

        result = self._execute(args)
        if result.success:
            if expected_duration is not None and not self._validate_duration(output_path, expected_duration):
                return FFmpegResult(False, output_path, 'FFMPEG_DURATION_MISMATCH', result.stderr)
            return result

        recoverable = result.error_code in {'FFMPEG_CODEC_ERROR', 'FFMPEG_TIMESTAMP_ERROR'}
        if recoverable:
            fixed_args = self._apply_single_recovery(args)
            if fixed_args is not None:
                recovered = self._execute(fixed_args)
                recovered.attempted_fix = True
                if recovered.success:
                    if expected_duration is not None and not self._validate_duration(output_path, expected_duration):
                        return FFmpegResult(False, output_path, 'FFMPEG_DURATION_MISMATCH', recovered.stderr, attempted_fix=True)
                    return recovered
                return recovered

        return result

    def _execute(self, args: list[str]) -> FFmpegResult:
        logger.info('ffmpeg.execute', command=args)
        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=self.timeout_seconds, check=False)
        except subprocess.TimeoutExpired as exc:
            return FFmpegResult(False, None, 'FFMPEG_TIMEOUT', str(exc))

        if proc.returncode != 0:
            return FFmpegResult(False, None, self._categorize_error(proc.stderr), proc.stderr)

        output_path = args[-1]
        if not self._validate_output_file(output_path):
            return FFmpegResult(False, output_path, 'FFMPEG_EMPTY_OUTPUT', proc.stderr)

        return FFmpegResult(True, output_path, None, proc.stderr)

    @staticmethod
    def _validate_output_file(path: str) -> bool:
        p = Path(path)
        return p.exists() and p.stat().st_size > 0

    @staticmethod
    def _categorize_error(stderr: str) -> str:
        s = stderr.lower()
        if 'unknown decoder' in s or 'invalid data found' in s or 'codec' in s:
            return 'FFMPEG_CODEC_ERROR'
        if 'out of memory' in s:
            return 'FFMPEG_OOM'
        if 'timestamp' in s or 'non monotonically increasing dts' in s:
            return 'FFMPEG_TIMESTAMP_ERROR'
        return 'FFMPEG_EXEC_ERROR'

    @staticmethod
    def _apply_single_recovery(args: list[str]) -> list[str] | None:
        # Single automated recovery: force re-encode to H.264/AAC when codec/timestamp issue appears.
        if '-c:v' in args and '-c:a' in args:
            fixed = list(args)
            v_idx = fixed.index('-c:v') + 1
            a_idx = fixed.index('-c:a') + 1
            fixed[v_idx] = 'libx264'
            fixed[a_idx] = 'aac'
            if '-fflags' not in fixed:
                fixed[1:1] = ['-fflags', '+genpts']
            return fixed
        return None

    def _validate_duration(self, path: str, expected_duration: float) -> bool:
        probe_args = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', path]
        proc = subprocess.run(probe_args, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            return False
        payload = json.loads(proc.stdout)
        actual = float(payload['format']['duration'])
        return abs(actual - expected_duration) <= 1.0
