import pytest
from backend.services.ffmpeg_executor import FFmpegExecutor


def test_requires_ffmpeg_prefix(monkeypatch):
    monkeypatch.setattr('shutil.which', lambda *_: '/usr/bin/fake')
    executor = FFmpegExecutor()
    with pytest.raises(AssertionError):
        executor.run(['echo', 'x'])


def test_error_categorization(monkeypatch):
    monkeypatch.setattr('shutil.which', lambda *_: '/usr/bin/fake')
    executor = FFmpegExecutor()
    assert executor._categorize_error('Unknown decoder') == 'FFMPEG_CODEC_ERROR'
    assert executor._categorize_error('Out of memory') == 'FFMPEG_OOM'
