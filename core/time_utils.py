# core/time_utils.py
from __future__ import annotations
import re

_TIME_RE = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{1,2})(?:\.(\d{1,3}))?$")

def normalize_time(t: str) -> str:
    """
    Normalize time input to ffmpeg-friendly format:
    - seconds (e.g. '83.5') -> '00:01:23.500'
    - hh:mm:ss(.ms) stays normalized to hh:mm:ss.mmm
    """
    s = (t or "").strip()
    if not s:
        return ""

    # pure seconds
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        sec = float(s)
        hh = int(sec // 3600)
        sec -= hh * 3600
        mm = int(sec // 60)
        sec -= mm * 60
        ss = int(sec)
        ms = int(round((sec - ss) * 1000))
        if ms == 1000:
            ss += 1
            ms = 0
        if ss == 60:
            mm += 1
            ss = 0
        if mm == 60:
            hh += 1
            mm = 0
        return f"{hh:02d}:{mm:02d}:{ss:02d}.{ms:03d}"

    m = _TIME_RE.match(s)
    if not m:
        raise ValueError(f"Invalid time format: {t}")

    hh = int(m.group(1) or 0)
    mm = int(m.group(2))
    ss = int(m.group(3))
    ms = m.group(4) or "0"
    ms = ms.ljust(3, "0")[:3]
    return f"{hh:02d}:{mm:02d}:{ss:02d}.{ms}"
