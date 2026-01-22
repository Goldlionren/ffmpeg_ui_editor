# core/ffprobe_utils.py
from __future__ import annotations
import subprocess
import os
from typing import Optional

def get_duration_seconds(ffprobe_path: str, input_path: str) -> float:
    """
    Returns duration in seconds using ffprobe.
    """
    if not os.path.isfile(ffprobe_path):
        raise FileNotFoundError(f"ffprobe not found: {ffprobe_path}")

    # ffprobe prints duration as seconds (float)
    cmd = [
        ffprobe_path,
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        input_path,
    ]
    out = subprocess.check_output(cmd, stderr=subprocess.STDOUT).decode("utf-8", errors="ignore").strip()
    return float(out)
