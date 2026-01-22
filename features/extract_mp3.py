# features/extract_mp3.py
from __future__ import annotations
from typing import List, Optional

def build_args(input_mp4: str, output_mp3: str, start: str="", end: str="", quality_q: int=2) -> List[str]:
    args = ["-hide_banner", "-y"]
    if start:
        args += ["-ss", start]
    if end:
        args += ["-to", end]
    args += ["-i", input_mp4, "-vn", "-c:a", "libmp3lame", "-q:a", str(quality_q), output_mp3]
    return args
