# features/concat_mp3.py
from __future__ import annotations
from typing import List, Tuple
import os
import tempfile

def write_concat_list(mp3_paths: List[str]) -> str:
    """
    Creates a concat list file and returns its path.
    """
    fd, list_path = tempfile.mkstemp(prefix="ffconcat_", suffix=".txt")
    os.close(fd)

    # Use UTF-8 without BOM; escape single quotes by replacing with '\''
    lines = []
    for p in mp3_paths:
        p = os.path.abspath(p)
        # concat file lines accept: file 'path'
        # if path contains single quote, escape it
        safe = p.replace("'", r"'\''")
        lines.append(f"file '{safe}'")

    with open(list_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    return list_path

def build_args(list_txt: str, output_mp3: str, mode: str="copy") -> List[str]:
    """
    mode:
      - copy: -c copy (fast, requires compatible mp3s)
      - reencode: -c:a libmp3lame -q:a 2 (more compatible)
    """
    args = ["-hide_banner", "-y", "-f", "concat", "-safe", "0", "-i", list_txt]
    if mode == "copy":
        args += ["-c", "copy", output_mp3]
    else:
        args += ["-c:a", "libmp3lame", "-q:a", "2", output_mp3]
    return args
