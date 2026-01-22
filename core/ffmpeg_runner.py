# core/ffmpeg_runner.py
from __future__ import annotations
import os
from dataclasses import dataclass
from typing import Callable, Optional, List

from PySide6.QtCore import QObject, QProcess, Signal

@dataclass
class RunResult:
    exit_code: int
    stdout: str
    stderr: str

class FFmpegRunner(QObject):
    finished = Signal(int)  # exit code
    log_line = Signal(str)
    started = Signal()

    def __init__(self, ffmpeg_bin: str, parent: Optional[QObject]=None):
        super().__init__(parent)
        self.ffmpeg_bin = ffmpeg_bin
        self.proc: Optional[QProcess] = None
        self._stdout_buf: List[str] = []
        self._stderr_buf: List[str] = []

    def _exe(self, name: str) -> str:
        exe = os.path.join(self.ffmpeg_bin, name)
        if os.name == "nt" and not exe.lower().endswith(".exe"):
            exe += ".exe"
        return exe

    def validate(self) -> None:
        ffmpeg = self._exe("ffmpeg")
        ffprobe = self._exe("ffprobe")
        if not os.path.isfile(ffmpeg):
            raise FileNotFoundError(f"ffmpeg not found: {ffmpeg}")
        if not os.path.isfile(ffprobe):
            raise FileNotFoundError(f"ffprobe not found: {ffprobe}")

    def stop(self) -> None:
        if self.proc and self.proc.state() != QProcess.NotRunning:
            self.log_line.emit("Stopping process...")
            self.proc.kill()

    def run_ffmpeg(self, args: List[str]) -> None:
        self._run(self._exe("ffmpeg"), args)

    def run_ffprobe(self, args: List[str]) -> None:
        self._run(self._exe("ffprobe"), args)

    def _run(self, program: str, args: List[str]) -> None:
        self.validate()

        if self.proc and self.proc.state() != QProcess.NotRunning:
            raise RuntimeError("A process is already running.")

        self.proc = QProcess(self)
        self._stdout_buf.clear()
        self._stderr_buf.clear()

        self.proc.readyReadStandardOutput.connect(self._on_stdout)
        self.proc.readyReadStandardError.connect(self._on_stderr)
        self.proc.started.connect(lambda: self.started.emit())
        self.proc.finished.connect(self._on_finished)

        cmd = program + " " + " ".join([self._quote(a) for a in args])
        self.log_line.emit(f"> {cmd}")

        self.proc.start(program, args)

    def _on_stdout(self) -> None:
        if not self.proc:
            return
        data = bytes(self.proc.readAllStandardOutput()).decode("utf-8", errors="ignore")
        if data:
            self._stdout_buf.append(data)
            for line in data.splitlines():
                self.log_line.emit(line)

    def _on_stderr(self) -> None:
        if not self.proc:
            return
        data = bytes(self.proc.readAllStandardError()).decode("utf-8", errors="ignore")
        if data:
            self._stderr_buf.append(data)
            for line in data.splitlines():
                self.log_line.emit(line)

    def _on_finished(self, exit_code: int, _status) -> None:
        self.log_line.emit(f"Process finished. exit_code={exit_code}")
        self.finished.emit(exit_code)

    @staticmethod
    def _quote(s: str) -> str:
        if " " in s or "\t" in s or '"' in s:
            return '"' + s.replace('"', '\\"') + '"'
        return s
