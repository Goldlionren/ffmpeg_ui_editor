# main.py
from __future__ import annotations
import os
import sys
from typing import List

from PySide6.QtCore import QUrl, QSignalBlocker
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtWidgets import QSlider

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget,
    QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFileDialog, QTextEdit, QMessageBox, QGroupBox, QRadioButton,
    QListWidget, QListWidgetItem, QAbstractItemView
)
from PySide6.QtCore import Qt

from core.settings import get_ffmpeg_bin_path, set_ffmpeg_bin_path
from core.ffmpeg_runner import FFmpegRunner
from core.time_utils import normalize_time

from features.extract_mp3 import build_args as build_extract_args
from features.cut_media import build_args as build_cut_args
from features.concat_media import write_concat_list, build_args as build_concat_args


def show_error(parent: QWidget, title: str, msg: str) -> None:
    QMessageBox.critical(parent, title, msg)


def show_info(parent: QWidget, title: str, msg: str) -> None:
    QMessageBox.information(parent, title, msg)


class BaseTab(QWidget):
    def __init__(self, main_window: "MainWindow"):
        super().__init__()
        self.main = main_window


class ExtractTab(BaseTab):
    def __init__(self, main_window: "MainWindow"):
        super().__init__(main_window)
        self.input_edit = QLineEdit()
        self.output_edit = QLineEdit()
        self.start_edit = QLineEdit()
        self.end_edit = QLineEdit()

        self.btn_run = QPushButton("Run")
        self.btn_run.clicked.connect(self.on_run)

        layout = QVBoxLayout(self)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Input MP4:"))
        row1.addWidget(self.input_edit)
        b1 = QPushButton("Browse")
        b1.clicked.connect(self.browse_input)
        row1.addWidget(b1)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Output MP3:"))
        row2.addWidget(self.output_edit)
        b2 = QPushButton("Browse")
        b2.clicked.connect(self.browse_output)
        row2.addWidget(b2)
        layout.addLayout(row2)

        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Start (optional):"))
        row3.addWidget(self.start_edit)
        row3.addWidget(QLabel("End (optional):"))
        row3.addWidget(self.end_edit)
        layout.addLayout(row3)

        layout.addWidget(self.btn_run)
        layout.addStretch(1)

    def browse_input(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select MP4", "", "MP4 Files (*.mp4);;All Files (*.*)")
        if path:
            self.input_edit.setText(path)
            # default output
            base, _ = os.path.splitext(path)
            self.output_edit.setText(base + ".mp3")

    def browse_output(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save MP3", "", "MP3 Files (*.mp3)")
        if path:
            if not path.lower().endswith(".mp3"):
                path += ".mp3"
            self.output_edit.setText(path)

    def on_run(self):
        try:
            inp = self.input_edit.text().strip()
            out = self.output_edit.text().strip()
            if not inp or not os.path.isfile(inp):
                raise ValueError("Input MP4 is invalid.")
            if not out:
                raise ValueError("Output MP3 is required.")

            start = normalize_time(self.start_edit.text()) if self.start_edit.text().strip() else ""
            end = normalize_time(self.end_edit.text()) if self.end_edit.text().strip() else ""

            args = build_extract_args(inp, out, start=start, end=end, quality_q=2)
            self.main.run_ffmpeg(args)

        except Exception as e:
            show_error(self, "Extract MP3 Failed", str(e))


class CutTab(BaseTab):
    def __init__(self, main_window: "MainWindow"):
        super().__init__(main_window)
        self.input_edit = QLineEdit()
        self.output_edit = QLineEdit()
        self.start_edit = QLineEdit()
        self.end_edit = QLineEdit()

        # --- Player ---
        self.audio_output = QAudioOutput()
        self.player = QMediaPlayer()
        self.player.setAudioOutput(self.audio_output)

        self.btn_play = QPushButton("Play/Pause")
        self.btn_play.clicked.connect(self.toggle_play)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.sliderMoved.connect(self.on_slider_moved)

        self.lbl_time = QLabel("00:00:00.000 / 00:00:00.000")

        self.btn_set_start = QPushButton("Set Start = Current")
        self.btn_set_end = QPushButton("Set End = Current")
        self.btn_set_start.clicked.connect(self.set_start_from_current)
        self.btn_set_end.clicked.connect(self.set_end_from_current)

        # listen to player updates
        self.player.durationChanged.connect(self.on_duration_changed)
        self.player.positionChanged.connect(self.on_position_changed)

        # --- mode ---
        self.rb_fast = QRadioButton("Fast (stream copy)")
        self.rb_precise = QRadioButton("Precise (re-encode)")
        self.rb_fast.setChecked(True)

        self.btn_run = QPushButton("Run")
        self.btn_run.clicked.connect(self.on_run)

        layout = QVBoxLayout(self)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Input (mp4/mp3/flac):"))
        row1.addWidget(self.input_edit)
        b1 = QPushButton("Browse")
        b1.clicked.connect(self.browse_input)
        row1.addWidget(b1)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Output:"))
        row2.addWidget(self.output_edit)
        b2 = QPushButton("Browse")
        b2.clicked.connect(self.browse_output)
        row2.addWidget(b2)
        layout.addLayout(row2)

        # Player UI
        player_row = QHBoxLayout()
        player_row.addWidget(self.btn_play)
        player_row.addWidget(self.lbl_time)
        layout.addLayout(player_row)
        layout.addWidget(self.slider)

        set_row = QHBoxLayout()
        set_row.addWidget(self.btn_set_start)
        set_row.addWidget(self.btn_set_end)
        layout.addLayout(set_row)

        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Start (optional):"))
        row3.addWidget(self.start_edit)
        row3.addWidget(QLabel("End (optional):"))
        row3.addWidget(self.end_edit)
        layout.addLayout(row3)

        box = QGroupBox("Mode")
        box_l = QHBoxLayout(box)
        box_l.addWidget(self.rb_fast)
        box_l.addWidget(self.rb_precise)
        layout.addWidget(box)

        layout.addWidget(self.btn_run)
        layout.addStretch(1)

    def browse_input(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select media", "",
            "Media Files (*.mp4 *.mp3 *.flac);;All Files (*.*)"
        )
        if path:
            self.input_edit.setText(path)
            base, ext = os.path.splitext(path)
            self.output_edit.setText(base + "_cut" + ext.lower())
            self.load_media(path)

    def browse_output(self):
        # allow saving with any extension; user may choose manually
        path, _ = QFileDialog.getSaveFileName(self, "Save output", "", "All Files (*.*)")
        if path:
            self.output_edit.setText(path)

    # -------- Player helpers --------
    def load_media(self, path: str):
        url = QUrl.fromLocalFile(os.path.abspath(path))
        self.player.setSource(url)
        self.player.setPosition(0)

    def toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def on_duration_changed(self, dur_ms: int):
        self.slider.setRange(0, max(0, dur_ms))
        self._update_time_label(self.player.position(), dur_ms)

    def on_position_changed(self, pos_ms: int):
        # avoid feedback loop while user drags
        with QSignalBlocker(self.slider):
            self.slider.setValue(pos_ms)
        self._update_time_label(pos_ms, self.player.duration())

    def on_slider_moved(self, value: int):
        self.player.setPosition(value)

    def set_start_from_current(self):
        t = self._ms_to_time(self.player.position())
        self.start_edit.setText(t)

    def set_end_from_current(self):
        t = self._ms_to_time(self.player.position())
        self.end_edit.setText(t)

    def _update_time_label(self, pos_ms: int, dur_ms: int):
        self.lbl_time.setText(f"{self._ms_to_time(pos_ms)} / {self._ms_to_time(dur_ms)}")

    @staticmethod
    def _ms_to_time(ms: int) -> str:
        if ms < 0:
            ms = 0
        total_sec = ms / 1000.0
        hh = int(total_sec // 3600)
        total_sec -= hh * 3600
        mm = int(total_sec // 60)
        total_sec -= mm * 60
        ss = int(total_sec)
        mmm = int(round((total_sec - ss) * 1000))
        if mmm == 1000:
            ss += 1
            mmm = 0
        if ss == 60:
            mm += 1
            ss = 0
        if mm == 60:
            hh += 1
            mm = 0
        return f"{hh:02d}:{mm:02d}:{ss:02d}.{mmm:03d}"

    # -------- Run cut --------
    def on_run(self):
        try:
            inp = self.input_edit.text().strip()
            out = self.output_edit.text().strip()
            if not inp or not os.path.isfile(inp):
                raise ValueError("Input file is invalid.")
            if not out:
                raise ValueError("Output path is required.")

            # keep your existing time normalization rule
            start = normalize_time(self.start_edit.text()) if self.start_edit.text().strip() else ""
            end = normalize_time(self.end_edit.text()) if self.end_edit.text().strip() else ""

            mode = "fast" if self.rb_fast.isChecked() else "precise"
            args = build_cut_args(inp, out, start=start, end=end, mode=mode)
            self.main.run_ffmpeg(args)

        except Exception as e:
            show_error(self, "Cut Failed", str(e))


class ConcatTab(BaseTab):
    def __init__(self, main_window: "MainWindow"):
        super().__init__(main_window)

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.ExtendedSelection)

        self.output_edit = QLineEdit()

        self.rb_copy = QRadioButton("No re-encode (fast, requires compatible mp3s)")
        self.rb_reencode = QRadioButton("Compatibility (re-encode to mp3)")
        self.rb_reencode.setChecked(True)

        btn_add = QPushButton("Add File(s)")
        btn_add.clicked.connect(self.add_files)
        btn_remove = QPushButton("Remove Selected")
        btn_remove.clicked.connect(self.remove_selected)
        btn_up = QPushButton("Move Up")
        btn_up.clicked.connect(self.move_up)
        btn_down = QPushButton("Move Down")
        btn_down.clicked.connect(self.move_down)

        btn_out = QPushButton("Browse Output")
        btn_out.clicked.connect(self.browse_output)

        self.btn_run = QPushButton("Run")
        self.btn_run.clicked.connect(self.on_run)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Input file list (order matters):"))
        layout.addWidget(self.list_widget)

        row_btns = QHBoxLayout()
        row_btns.addWidget(btn_add)
        row_btns.addWidget(btn_remove)
        row_btns.addWidget(btn_up)
        row_btns.addWidget(btn_down)
        layout.addLayout(row_btns)

        row_out = QHBoxLayout()
        row_out.addWidget(QLabel("Output MP3:"))
        row_out.addWidget(self.output_edit)
        row_out.addWidget(btn_out)
        layout.addLayout(row_out)

        box = QGroupBox("Mode")
        box_l = QHBoxLayout(box)
        box_l.addWidget(self.rb_copy)
        box_l.addWidget(self.rb_reencode)
        layout.addWidget(box)

        layout.addWidget(self.btn_run)
        layout.addStretch(1)

    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select files to concat",
            "",
            "Media Files (*.mp3 *.flac *.mp4);;MP3 (*.mp3);;FLAC (*.flac);;MP4 (*.mp4);;All Files (*.*)"
        )
        if not paths:
            return

        # Determine expected extension based on existing list or first picked file
        existing_ext = None
        if self.list_widget.count() > 0:
            first_existing = self.list_widget.item(0).text()
            existing_ext = os.path.splitext(first_existing)[1].lower()

        picked_ext = os.path.splitext(paths[0])[1].lower()
        expected_ext = existing_ext or picked_ext

        # Validate: no mixed input
        for p in paths:
            if os.path.splitext(p)[1].lower() != expected_ext:
                show_error(self, "Invalid Input", f"Do not mix formats. Expected {expected_ext}, but got:\n{p}")
                return

        for p in paths:
            if p and os.path.isfile(p):
                self.list_widget.addItem(QListWidgetItem(p))

        # default output name
        if not self.output_edit.text().strip():
            base, _ = os.path.splitext(paths[0])
            self.output_edit.setText(base + "_concat" + expected_ext)

    def remove_selected(self):
        for item in self.list_widget.selectedItems():
            row = self.list_widget.row(item)
            self.list_widget.takeItem(row)

    def move_up(self):
        row = self.list_widget.currentRow()
        if row > 0:
            item = self.list_widget.takeItem(row)
            self.list_widget.insertItem(row - 1, item)
            self.list_widget.setCurrentRow(row - 1)

    def move_down(self):
        row = self.list_widget.currentRow()
        if row < self.list_widget.count() - 1:
            item = self.list_widget.takeItem(row)
            self.list_widget.insertItem(row + 1, item)
            self.list_widget.setCurrentRow(row + 1)

    def browse_output(self):
        # If list has items, constrain filter to that extension
        ext = ".mp3"
        if self.list_widget.count() > 0:
            ext = os.path.splitext(self.list_widget.item(0).text())[1].lower() or ".mp3"

        if ext == ".mp4":
            flt = "MP4 (*.mp4)"
        elif ext == ".flac":
            flt = "FLAC (*.flac)"
        else:
            flt = "MP3 (*.mp3)"

        path, _ = QFileDialog.getSaveFileName(self, "Save output", "", flt)
        if path:
            if not path.lower().endswith(ext):
                path += ext
            self.output_edit.setText(path)

    def on_run(self):
        try:
            out = self.output_edit.text().strip()
            if not out:
                raise ValueError("Output file is required.")

            paths: List[str] = []
            for i in range(self.list_widget.count()):
                paths.append(self.list_widget.item(i).text())

            if len(paths) < 2:
                raise ValueError("Please add at least 2 files.")

            for p in paths:
                if not os.path.isfile(p):
                    raise ValueError(f"Missing file: {p}")

            # Validate no mixed formats
            expected_ext = os.path.splitext(paths[0])[1].lower()
            for p in paths:
                if os.path.splitext(p)[1].lower() != expected_ext:
                    raise ValueError(f"Do not mix formats. Expected {expected_ext}, got {p}")

            # Ensure output extension matches input extension (recommended)
            if os.path.splitext(out)[1].lower() != expected_ext:
                raise ValueError(f"Output extension must match input: {expected_ext}")

            list_txt = write_concat_list(paths)
            self.main._temp_concat_list = list_txt

            mode = "copy" if self.rb_copy.isChecked() else "reencode"
            ext = expected_ext.lstrip(".")  # 'mp3'/'flac'/'mp4'

            args = build_concat_args(list_txt, out, ext=ext, mode=mode)
            self.main.run_ffmpeg(args)

        except Exception as e:
            show_error(self, "Concat Failed", str(e))



class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FFmpeg UI Editor (MVP)")
        self.resize(980, 680)

        self._temp_concat_list = None

        root = QWidget()
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)

        # Top: ffmpeg bin path
        top = QHBoxLayout()
        top.addWidget(QLabel("FFmpeg bin path:"))
        self.ffmpeg_path_edit = QLineEdit(get_ffmpeg_bin_path())
        top.addWidget(self.ffmpeg_path_edit)
        btn_set = QPushButton("Set")
        btn_set.clicked.connect(self.on_set_ffmpeg_path)
        top.addWidget(btn_set)
        btn_browse = QPushButton("Browse")
        btn_browse.clicked.connect(self.on_browse_ffmpeg_path)
        top.addWidget(btn_browse)
        root_layout.addLayout(top)

        # Tabs
        self.tabs = QTabWidget()
        self.tab_extract = ExtractTab(self)
        self.tab_cut = CutTab(self)
        self.tab_concat = ConcatTab(self)

        self.tabs.addTab(self.tab_extract, "MP4 → MP3 (Extract)")
        self.tabs.addTab(self.tab_cut, "Media Cut")
        self.tabs.addTab(self.tab_concat, "Media Concat")
        root_layout.addWidget(self.tabs, 1)

        # Log
        root_layout.addWidget(QLabel("Log:"))
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        root_layout.addWidget(self.log, 2)

        # Bottom buttons
        bottom = QHBoxLayout()
        self.btn_cancel = QPushButton("Cancel Current Task")
        self.btn_cancel.clicked.connect(self.on_cancel)
        self.btn_cancel.setEnabled(False)
        bottom.addWidget(self.btn_cancel)
        bottom.addStretch(1)
        root_layout.addLayout(bottom)

        self.runner = None  # type: FFmpegRunner | None

    def append_log(self, s: str) -> None:
        self.log.append(s)

    def on_set_ffmpeg_path(self):
        p = self.ffmpeg_path_edit.text().strip()
        set_ffmpeg_bin_path(p)
        show_info(self, "Saved", f"FFmpeg bin path saved:\n{p}")

    def on_browse_ffmpeg_path(self):
        # select folder (bin directory)
        folder = QFileDialog.getExistingDirectory(self, "Select FFmpeg bin folder")
        if folder:
            self.ffmpeg_path_edit.setText(folder)
            set_ffmpeg_bin_path(folder)

    def _set_busy(self, busy: bool):
        self.btn_cancel.setEnabled(busy)
        # disable run buttons while busy
        self.tab_extract.btn_run.setEnabled(not busy)
        self.tab_cut.btn_run.setEnabled(not busy)
        self.tab_concat.btn_run.setEnabled(not busy)

    def run_ffmpeg(self, args: List[str]) -> None:
        ffmpeg_bin = self.ffmpeg_path_edit.text().strip()
        if not ffmpeg_bin:
            show_error(self, "Missing FFmpeg", "Please set FFmpeg bin path first (e.g. F:\\ffmpeg\\bin).")
            return

        self.runner = FFmpegRunner(ffmpeg_bin, self)
        self.runner.log_line.connect(self.append_log)
        self.runner.started.connect(lambda: self._set_busy(True))
        self.runner.finished.connect(self.on_finished)

        try:
            self.runner.run_ffmpeg(args)
        except Exception as e:
            self._set_busy(False)
            show_error(self, "Run Failed", str(e))

    def on_cancel(self):
        if self.runner:
            self.runner.stop()

    def on_finished(self, exit_code: int):
        self._set_busy(False)
        if exit_code == 0:
            show_info(self, "Done", "Task completed successfully.")
        else:
            show_error(self, "FFmpeg Error", f"Task failed (exit_code={exit_code}).\nCheck the log for details.")

        # optional: cleanup temp concat list (MVP可不删；这里演示删)
        if self._temp_concat_list and os.path.isfile(self._temp_concat_list):
            try:
                os.remove(self._temp_concat_list)
            except Exception:
                pass
        self._temp_concat_list = None


def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
