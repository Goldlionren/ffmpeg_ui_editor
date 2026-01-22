# FFmpeg UI Editor (PySide6)

A lightweight desktop UI wrapper around FFmpeg for common media operations.

## Features (MVP)
- Extract audio from MP4 to MP3 with optional start/end time
- Cut media (MP4/MP3/FLAC) with optional start/end time
  - Built-in player with seek bar for precise positioning
  - One-click set Start/End to current playback position
- Concat media (MP4/MP3/FLAC) without mixing formats per task
  - Fast mode: stream copy
  - Compatibility mode: re-encode

## Requirements
- Windows recommended (tested)
- Python 3.11+
- FFmpeg installed (user-configured bin path, e.g. `F:\ffmpeg\bin`)

## Setup
```bash
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
