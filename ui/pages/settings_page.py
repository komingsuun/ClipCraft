import os

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
    QScrollArea, QVBoxLayout, QWidget, QSpinBox, QDoubleSpinBox,
)

from core.common import STYLESHEET
from core.config import config_path, load_config, reset_config, save_config
from core.downloader import COOKIE_BROWSERS
from core.ffmpeg import ffmpeg_version, get_ffmpeg, get_ffprobe


class _PathRow(QWidget):
    """LineEdit + tombol Browse (file atau folder)."""

    def __init__(self, mode: str = "dir"):
        super().__init__()
        self.setObjectName("settingsPage")
        self.mode = mode
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit()
        layout.addWidget(self.edit)
        btn = QPushButton("Browse…")
        btn.clicked.connect(self._browse)
        layout.addWidget(btn)

    def _browse(self):
        if self.mode == "dir":
            path = QFileDialog.getExistingDirectory(self, "Select Folder", self.edit.text() or "")
        else:
            path, _ = QFileDialog.getOpenFileName(self, "Select File", self.edit.text() or "")
        if path:
            self.edit.setText(path)

    def text(self) -> str:
        return self.edit.text().strip()

    def setText(self, value: str):
        self.edit.setText(value or "")


class SettingsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()
        self._load_into_ui(load_config())
        self.setStyleSheet(STYLESHEET)

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(12)

        header = QLabel("Settings")
        header.setObjectName("header")
        outer.addWidget(header)
        subtitle = QLabel("Global preference will be saved after click save.")
        subtitle.setObjectName("subtitle")
        outer.addWidget(subtitle)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        form_root = QVBoxLayout(content)
        form_root.setContentsMargins(0, 0, 0, 0)
        form_root.setSpacing(12)

        # --- Cutter defaults ---

        g_cutter = QGroupBox("Video Cutter")
        f_cutter = QFormLayout(g_cutter)
        self.reencode_cb = QCheckBox(
            "Re-encode frame-by-frame for acuracy - slightly slower"
        )
        self.watermark_cb = QCheckBox("Add watermark in video")
        self.extractmp3_cb = QCheckBox("Automatically extract MP3")
        self.wm_output_dir  = _PathRow("dir")
        self.wm_logo_path = _PathRow("file")
        self.wm_mp3_dir = _PathRow("dir")

        self.wm_logo_width_ratio = QDoubleSpinBox()
        self.wm_logo_width_ratio.setMinimumHeight(35)
        self.wm_logo_width_ratio.setRange(0.0, 10.0)
        self.wm_logo_width_ratio.setSingleStep(0.01)
        self.wm_logo_width_ratio.setDecimals(2)
        self.wm_logo_width_ratio.setValue(0.35)

        self.wm_position = QComboBox()
        self.wm_position.setMinimumHeight(35)
        for label, value in [
            ("Top left", "top-left"), ("Top right", "top-right"),
            ("Bottom left", "bottom-left"), ("Bottom right", "bottom-right"),
        ]:
            self.wm_position.addItem(label, value)
        self.wm_margin = QSpinBox()
        self.wm_margin.setMinimumHeight(35)
        self.wm_margin.setRange(0, 100)
        self.wm_margin.setSingleStep(1)
        self.wm_margin.setValue(60)

        self.wm_opacity = QDoubleSpinBox()
        self.wm_opacity.setMinimumHeight(35)
        self.wm_opacity.setRange(0.0, 10.0)
        self.wm_opacity.setSingleStep(0.01)
        self.wm_opacity.setDecimals(2)
        self.wm_opacity.setValue(0.4)

        #  --- Cutter ---
        f_cutter.addRow("", self.reencode_cb)
        f_cutter.addRow("", self.watermark_cb)
        f_cutter.addRow("", self.extractmp3_cb)
        f_cutter.addRow("Output directory", self.wm_output_dir)
        f_cutter.addRow("Wallpaper path", self.wm_logo_path)
        f_cutter.addRow("Wallpaper width ratio", self.wm_logo_width_ratio)
        f_cutter.addRow("Wallpaper position", self.wm_position)
        f_cutter.addRow("Wallpaper margin", self.wm_margin)
        f_cutter.addRow("Wallpaper opacity", self.wm_opacity)
        form_root.addWidget(g_cutter)

        # --- Paths ---
        g_paths = QGroupBox("Location & Runtime")
        f_paths = QFormLayout(g_paths)
        self.download_dir = _PathRow("dir")
        self.compressed_dir = _PathRow("dir")
        self.cut_dir = _PathRow("dir")
        self.mp3_dir = _PathRow("dir")
        self.ffmpeg_path = _PathRow("file")
        self.ffprobe_path = _PathRow("file")
        self.node_path = _PathRow("file")
        f_paths.addRow("Downloaded folder", self.download_dir)
        f_paths.addRow("Compressed folder", self.compressed_dir)
        f_paths.addRow("Cutter folder", self.cut_dir)
        f_paths.addRow("MP3 folder", self.mp3_dir)
        f_paths.addRow("ffmpeg path (optional)", self.ffmpeg_path)
        f_paths.addRow("ffprobe path (optional)", self.ffprobe_path)
        f_paths.addRow("Node path (optional)", self.node_path)
        self.ffmpeg_status = QLabel("-")
        self.ffmpeg_status.setObjectName("detailLabel")
        f_paths.addRow("FFmpeg Status", self.ffmpeg_status)
        check_row = QHBoxLayout()
        self.check_btn = QPushButton("FFmpeg check")
        self.check_btn.clicked.connect(self._check_ffmpeg)
        open_cfg_btn = QPushButton("Open config folder")
        open_cfg_btn.clicked.connect(self._open_config_folder)
        check_row.addWidget(self.check_btn)
        check_row.addWidget(open_cfg_btn)
        check_row.addStretch()
        f_paths.addRow("", self._wrap(check_row))
        form_root.addWidget(g_paths)

        # --- Downloader defaults ---
        g_dl = QGroupBox("Default Downloader")
        f_dl = QFormLayout(g_dl)
        self.cookies_combo = QComboBox()
        for label, value in COOKIE_BROWSERS:
            self.cookies_combo.addItem(label, value)
        self.preset_combo = QComboBox()
        for label, value in [
            ("Original", "Original"), ("High", "High"),
            ("Balanced", "Balanced"), ("Compact", "Compact"), ("Small", "Small"),
        ]:
            self.preset_combo.addItem(label, value)
        self.noplaylist_cb = QCheckBox("Only download 1 video (no playlist)")
        f_dl.addRow("Browser cookie", self.cookies_combo)
        f_dl.addRow("Compression preset", self.preset_combo)
        f_dl.addRow("", self.noplaylist_cb)
        form_root.addWidget(g_dl)

        # --- UI ---
        g_ui = QGroupBox("UI Behaviour")
        f_ui = QFormLayout(g_ui)
        self.confirm_exit_cb = QCheckBox("Quit confirmation while processing")
        self.autoscroll_cb = QCheckBox("Auto-scroll log")
        self.open_folder_cb = QCheckBox("Open folder after finished")
        f_ui.addRow("", self.confirm_exit_cb)
        f_ui.addRow("", self.autoscroll_cb)
        f_ui.addRow("", self.open_folder_cb)
        form_root.addWidget(g_ui)

        form_root.addStretch()
        scroll.setWidget(content)
        outer.addWidget(scroll, stretch=1)

        # --- Actions ---
        actions = QHBoxLayout()
        self.save_btn = QPushButton("Save")
        self.save_btn.setObjectName("primaryBtn")
        self.save_btn.clicked.connect(self._save)
        reset_btn = QPushButton("Reset to Default")
        reset_btn.setObjectName("cleanLogBtn")
        reset_btn.clicked.connect(self._reset)
        actions.addWidget(self.save_btn)
        actions.addWidget(reset_btn)
        actions.addStretch()
        outer.addLayout(actions)

    @staticmethod
    def _wrap(layout) -> QWidget:
        w = QWidget()
        w.setLayout(layout)
        return w

    def _load_into_ui(self, cfg: dict):
        c = cfg.get("cutter", {})
        self.reencode_cb.setChecked(bool(c.get("re_encode", False)))
        self.watermark_cb.setChecked(bool(c.get("add_watermark", False)))
        self.extractmp3_cb.setChecked(bool(c.get("extract_mp3", False)))

        self.wm_output_dir.setText(c["output_dir"])
        self.wm_logo_path.setText(c["logo_path"])
        self.wm_logo_width_ratio.setValue(c['logo_width_ratio'])

        idx = self.wm_position.findData(c.get("position"))
        self.wm_position.setCurrentIndex(max(0, idx))

        self.wm_margin.setValue(c['margin'])

        self.wm_opacity.setValue(c['opacity'])

        p = cfg["paths"]
        self.download_dir.setText(p["download_dir"])
        self.compressed_dir.setText(p["compressed_dir"])
        self.cut_dir.setText(p["cut_dir"])
        self.mp3_dir.setText(p["mp3_dir"])
        self.ffmpeg_path.setText(p["ffmpeg_path"])
        self.ffprobe_path.setText(p["ffprobe_path"])
        self.node_path.setText(p["node_path"])

        d = cfg["downloader"]
        idx = self.cookies_combo.findData(d.get("cookies_browser"))
        self.cookies_combo.setCurrentIndex(max(0, idx))
        idx = self.preset_combo.findData(d.get("compression_preset", "Balanced"))
        self.preset_combo.setCurrentIndex(max(0, idx))
        self.noplaylist_cb.setChecked(bool(d.get("noplaylist", True)))

        u = cfg["ui"]
        self.confirm_exit_cb.setChecked(bool(u.get("confirm_on_exit", True)))
        self.autoscroll_cb.setChecked(bool(u.get("auto_scroll_log", True)))
        self.open_folder_cb.setChecked(bool(u.get("open_folder_on_finish", False)))
        self._check_ffmpeg(silent=True)

    def _collect(self) -> dict:
        return {
            "cutter": {
                "re_encode": self.reencode_cb.isChecked(),
                "add_watermark": self.watermark_cb.isChecked(),
                "extract_mp3": self.extractmp3_cb.isChecked(),
                "output_dir": self.wm_output_dir.text(),
                "logo_path": self.wm_logo_path.text(),
                "logo_width_ratio": self.wm_logo_width_ratio.value(),
                "position": self.wm_position.currentData(),
                "margin": self.wm_margin.value(),
                "opacity": self.wm_opacity.value(),
            },
            "paths": {
                "download_dir": self.download_dir.text() or "downloads",
                "compressed_dir": self.compressed_dir.text() or "downloads/compressed",
                "cut_dir": self.cut_dir.text() or "downloads/cut",
                "mp3_dir": self.mp3_dir.text() or "downloads/mp3",
                "ffmpeg_path": self.ffmpeg_path.text(),
                "ffprobe_path": self.ffprobe_path.text(),
                "node_path": self.node_path.text(),
            },
            "downloader": {
                "cookies_browser": self.cookies_combo.currentData(),
                "noplaylist": self.noplaylist_cb.isChecked(),
                "compression_preset": self.preset_combo.currentData(),
            },
            "ui": {
                "theme": "dark",
                "confirm_on_exit": self.confirm_exit_cb.isChecked(),
                "auto_scroll_log": self.autoscroll_cb.isChecked(),
                "open_folder_on_finish": self.open_folder_cb.isChecked(),
            },
        }

    def _save(self):
        try:
            save_config(self._collect())
            QMessageBox.information(self, "Saved", f"Config disimpan di:\n{config_path()}")
        except Exception as exc:
            QMessageBox.critical(self, "Failed", f"Can't save config:\n{exc}")

    def _reset(self):
        if QMessageBox.question(
            self, "Reset", "Reset to default settings?"
        ) != QMessageBox.Yes:
            return
        cfg = reset_config()
        self._load_into_ui(cfg)

    def _check_ffmpeg(self, silent: bool = False):
        try:
            ff = get_ffmpeg()
            fp = get_ffprobe()
            ver = ffmpeg_version()
            self.ffmpeg_status.setText(f"OK — {ver}\nffmpeg: {ff}\nffprobe: {fp}")
            if not silent:
                QMessageBox.information(self, "FFmpeg", "FFmpeg detected.")
        except Exception as exc:
            self.ffmpeg_status.setText(f"Failed: {exc}")
            if not silent:
                QMessageBox.warning(self, "FFmpeg", str(exc))

    def _open_config_folder(self):
        folder = os.path.dirname(config_path())
        try:
            if os.name == "nt":
                os.startfile(folder)  # type: ignore[attr-defined]
            elif os.uname().sysname == "Darwin":
                os.system(f'open "{folder}"')
            else:
                os.system(f'xdg-open "{folder}"')
        except Exception:
            pass