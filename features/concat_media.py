# features/concat_media.py
from __future__ import annotations
from typing import List
import os
import tempfile

def write_concat_list(paths: List[str]) -> str:
    """
    Creates a concat list file and returns its path.
    """
    fd, list_path = tempfile.mkstemp(prefix="ffconcat_", suffix=".txt")
    os.close(fd)

    lines = []
    for p in paths:
        p = os.path.abspath(p)
        safe = p.replace("'", r"'\''")
        lines.append(f"file '{safe}'")

    with open(list_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    return list_path

def build_args(list_txt: str, output_path: str, ext: str, mode: str="copy") -> List[str]:
    """
    ext: 'mp3' | 'flac' | 'mp4'
    mode:
      - copy: stream copy (fast, requires compatible streams)
      - reencode: re-encode to a sensible default for each format
    """
    args = ["-hide_banner", "-y", "-f", "concat", "-safe", "0", "-i", list_txt]

    if mode == "copy":
        args += ["-c", "copy", output_path]
        return args

    # re-encode (more compatible)
    if ext == "mp3":
        args += ["-c:a", "libmp3lame", "-q:a", "2", output_path]
        return args

    if ext == "flac":
        args += ["-c:a", "flac", output_path]
        return args

    if ext == "mp4":
        # generic safe defaults: H.264 + AAC
        # (works for normal mp4 video+audio; for audio-only mp4 it also works)
        args += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                 "-c:a", "aac", "-b:a", "192k",
                 output_path]
        return args

    # fallback
    args += ["-c:a", "libmp3lame", "-q:a", "2", output_path]
    return args
