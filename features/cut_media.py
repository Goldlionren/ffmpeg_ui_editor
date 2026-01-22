# features/cut_media.py
from __future__ import annotations
from typing import List
import os

def _ext(path: str) -> str:
    return os.path.splitext(path)[1].lower().lstrip(".")

def build_args(input_path: str, output_path: str, start: str="", end: str="", mode: str="fast") -> List[str]:
    """
    Supports input/output: mp4, mp3, flac
    mode:
      - fast: stream copy where possible
      - precise: re-encode to a sensible default for each format
    """
    ext = _ext(input_path)

    args = ["-hide_banner", "-y"]
    if start:
        args += ["-ss", start]
    if end:
        args += ["-to", end]
    args += ["-i", input_path]

    if mode == "fast":
        # stream copy (fast); for MP3/FLAC usually works, MP4 also works but may be non-keyframe accurate.
        args += ["-c", "copy", output_path]
        return args

    # precise: re-encode (accurate cut)
    if ext == "mp4":
        args += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                 "-c:a", "aac", "-b:a", "192k", output_path]
        return args

    if ext == "mp3":
        args += ["-vn", "-c:a", "libmp3lame", "-q:a", "2", output_path]
        return args

    if ext == "flac":
        args += ["-vn", "-c:a", "flac", output_path]
        return args

    # fallback: try re-encode audio only
    args += ["-vn", "-c:a", "libmp3lame", "-q:a", "2", output_path]
    return args
