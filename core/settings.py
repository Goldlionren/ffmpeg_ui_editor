# core/settings.py
from __future__ import annotations
from PySide6.QtCore import QSettings

_ORG = "FFmpegUIEditor"
_APP = "FFmpegUIEditor"

_KEY_FFMPEG_BIN = "ffmpeg/bin_path"

def _settings() -> QSettings:
    return QSettings(_ORG, _APP)

def get_ffmpeg_bin_path() -> str:
    return _settings().value(_KEY_FFMPEG_BIN, "", type=str)

def set_ffmpeg_bin_path(path: str) -> None:
    _settings().setValue(_KEY_FFMPEG_BIN, path.strip())
