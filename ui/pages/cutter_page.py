import os
import sys

from PySide6 import QtCore, QtWidgets
from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QIcon, QDragEnterEvent, QDropEvent, QFont
from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QProgressBar, QPushButton,
    QVBoxLayout, QWidget, QSizePolicy, QDialog, QToolBar, )

from core.common import STYLESHEET
from core.config import load_config
from core.downloader import COOKIE_BROWSERS
from core.ffmpeg import probe_media
from core.segment_workers import HeatmapCheckWorker, MostPlayedDownloadWorker
from core.video_cutter import ensure_cut_dir
from core.workers import CutterWorker, TextBurnInWorker, ThumbnailWorker, ClipCraftDownloadWorker, LogoBurnInWorker
from core.config import load_config
from ui.widgets.custom_title_bar import CustomTitleBar
from ui.widgets.log_widget import LogWidget
from ui.widgets.text_edit_dialog import TextEditDialog
from ui.widgets.text_item import TextItem
from ui.widgets.timeline_widget import TimelineWidget
from ui.widgets.video_preview_widget import VideoPreviewWidget


def _parse_time(text: str) -> float:
    text = (text or "").strip()
    if not text:
        raise ValueError("kosong")
    parts = text.split(":")
    if len(parts) == 1:
        return float(parts[0])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    raise ValueError("invalid time format")

def _fmt_time(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    if h:
        return f"{h}:{m:02d}:{s:05.2f}"
    return f"{m}:{s:05.2f}"

class DownloadByUrlDialog(QDialog):
    # Sinyal untuk meneruskan file hasil unduhan ke video cutter.
    download_ready = QtCore.Signal(str, dict)   # filepath, info

    TMP_DIR = os.path.join("downloads", "tmp")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(STYLESHEET)
        self.setWindowFlags(
            QtCore.Qt.WindowType.Dialog
            | QtCore.Qt.WindowType.FramelessWindowHint
            | QtCore.Qt.WindowType.Popup
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setModal(True)
        self._drag_pos = None

        # Pastikan folder tmp ada.
        os.makedirs(self.TMP_DIR, exist_ok=True)

        cfg = load_config()
        self.worker = None
        self.heatmap_worker = None
        self._downloaded_filepath = None
        self._downloaded_info = None

        self._build_ui(cfg)
        self._apply_title_bar_style()
        self._title_bar.installEventFilter(self)

    # ------------------------------------------------------------------ UI
    def _build_ui(self, cfg):
        main_frame = QFrame(self)
        main_frame.setFrameShape(QFrame.Shape.StyledPanel)
        main_frame.setFrameShadow(QFrame.Shadow.Raised)

        main_layout = QVBoxLayout(main_frame)
        # main_layout.setContentsMargins(10, 0, 10, 0)
        # main_layout.setSpacing(0)

        self._title_bar = CustomTitleBar(self, title="ClipCraft | Cutter for video URL", only_close=True)
        # self._title_bar.setStyleSheet("font-size: 16px; font-weight: 600;")
        main_layout.addWidget(self._title_bar)

        # ---------------- Body ----------------
        frame = QFrame()
        frame.setFrameShape(QFrame.Shape.StyledPanel)
        frame.setFrameShadow(QFrame.Shadow.Raised)
        frame.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        frame.setStyleSheet(
            "background-color: rgb(30, 30, 30); padding: 10px;"
        )
        body = QVBoxLayout(frame)
        body.setContentsMargins(0, 10, 0, 0)
        body.setSpacing(0)

        # URL
        url_row = QHBoxLayout()
        url_row.setContentsMargins(0,0,0,0)
        url_row.setSpacing(10)
        label_url = QLabel("URL Video")
        label_url.setObjectName("label_input_url")
        label_url.setStyleSheet("background-color: transparent; border: 1px")
        url_row.addWidget(label_url)

        self.input_url = QLineEdit(frame)
        self.input_url.setPlaceholderText("🔗 Copy paste video URL here...")
        self.input_url.setObjectName("input_url")
        self.input_url.setMinimumWidth(400)
        self.input_url.setMinimumHeight(40)
        self.input_url.setStyleSheet("""
                    /* ===== QLineEdit normal ===== */
                    QLineEdit {
                        background-color: #273449;
                        color: #e2e8f0;
                        border: 1px solid #334155;
                        border-radius: 4px;
                        padding: 4px 8px;
                        selection-background-color: #3b82f6;
                        selection-color: #ffffff;
                        placeholder-text-color: orange;   /* Qt 5.12+ */
                        font-weight: 600;
                        font-size: 14px;
                    }

                    /* ===== Hover ===== */
                    QLineEdit:hover {
                        border: 1px solid #475569;
                        background-color: #2d3b52;
                    }

                    /* ===== Fokus ===== */
                    QLineEdit:focus {
                        border: 1px solid #3b82f6;
                        background-color: #2d3b52;
                    }

                    /* ===== Disabled ===== */
                    QLineEdit:disabled {
                        background-color: #1a2333;
                        color: #64748b;
                        border: 1px solid #263244;
                    }

                    /* ===== Read-only ===== */
                    QLineEdit:read-only {
                        background-color: #1f2a3c;
                        color: #94a3b8;
                        border: 1px solid #2c3a50;
                    }

                    /* ===== Placeholder (fallback kalau versi Qt lama) ===== */
                    QLineEdit[echoMode="0"] {
                        /* tidak bisa styling placeholder langsung di versi lama,
                           tapi properti di atas sudah cukup untuk Qt baru */
                    }

                    /* ===== QLineEdit dengan clear button ===== */
                    QLineEdit QToolButton {
                        background: transparent;
                        border: none;
                        padding: 0;
                    }

                    QLineEdit QToolButton:hover {
                        background-color: #364660;
                        border-radius: 3px;
                    }

                    /* ===== QLineEdit dengan icon/action di dalam (misal search) ===== */
                    QLineEdit QToolButton:pressed {
                        background-color: #4a90d9;
                    }""")
        self.input_url.returnPressed.connect(self.download)
        url_row.addWidget(self.input_url, stretch=1)
        body.addLayout(url_row)

        # Cookies + Compression
        opt_row = QHBoxLayout()
        opt_row.addWidget(self._label("Cookie Browser"))
        self.cookies_combo = QtWidgets.QComboBox()
        for label, value in COOKIE_BROWSERS:
            self.cookies_combo.addItem(label, value)
        idx = self.cookies_combo.findData(
            cfg["downloader"]["cookies_browser"]
        )
        self.cookies_combo.setCurrentIndex(max(0, idx))
        self.cookies_combo.setMinimumWidth(160)
        self.cookies_combo.setStyleSheet("""
                    /* ===== Kotak QComboBox ===== */
                    QComboBox {
                        background-color: #273449;
                        color: #e2e8f0;
                        border: 1px solid #334155;
                        border-radius: 4px;
                        padding: 4px 20px 4px 8px;   /* ruang kanan untuk panah */
                        min-width: 6em;
                    }

                    QComboBox:hover {
                        border: 1px solid #475569;
                        background-color: #2d3b52;
                    }

                    QComboBox:focus {
                        border: 1px solid #3b82f6;
                    }

                    QComboBox:disabled {
                        background-color: #1a2333;
                        color: #64748b;
                        border: 1px solid #263244;
                    }

                    /* ===== Tombol dropdown ===== */
                    QComboBox::drop-down {
                        subcontrol-origin: padding;
                        subcontrol-position: top right;
                        width: 20px;
                        border-left: 1px solid #334155;
                        background-color: #2d3b52;
                        border-top-right-radius: 4px;
                        border-bottom-right-radius: 4px;
                    }

                    QComboBox::drop-down:hover {
                        background-color: #364660;
                    }

                    /* ===== Panah dropdown ===== */
                    QComboBox::down-arrow {
                        /* pakai gambar sendiri, atau biarkan default dengan warna terang */
                        image: url(assets/down_arrow.svg);
                        width: 10px;
                        height: 10px;
                    }

                    QComboBox::down-arrow:disabled {
                        image: url(assets/down_arrow.svg);
                    }

                    /* ===== Teks placeholder (saat editable) ===== */
                    QComboBox[editable="true"] {
                        placeholder-text-color: #64748b;
                    }

                    /* ===== Daftar dropdown (popup item) ===== */
                    QComboBox QAbstractItemView {
                        background-color: #1e293b;
                        color: #e2e8f0;
                        border: 1px solid #334155;
                        border-radius: 4px;
                        selection-background-color: #3b82f6;  /* item terpilih */
                        selection-color: #ffffff;
                        outline: none;                         /* hilangkan dotted focus */
                        padding: 2px;
                    }

                    /* ===== Item di dalam daftar dropdown ===== */
                    QComboBox QAbstractItemView::item {
                        background-color: #1e293b;
                        color: #e2e8f0;
                        border: 1px solid #334155;
                        border-radius: 8px;
                        selection-background-color: #3b82f6;
                        selection-color: #ffffff;
                        outline: none;
                        padding: 4px;
                    }

                    QComboBox QAbstractItemView::item:hover {
                        background-color: #3d3d3d;
                    }

                    QComboBox QAbstractItemView::item:selected {
                        background-color: #4a90d9;
                        color: #ffffff;
                    }

                    /* ===== Scrollbar vertikal di popup (opsional, biar konsisten dark) ===== */
                    QComboBox QAbstractItemView QScrollBar:vertical {
                        background: #2b2b2b;
                        width: 10px;
                        margin: 0;
                        border: none;
                    }

                    QComboBox QAbstractItemView QScrollBar::handle:vertical {
                        background: #555555;
                        min-height: 20px;
                        border-radius: 5px;
                    }

                    QComboBox QAbstractItemView QScrollBar::handle:vertical:hover {
                        background: #6a6a6a;
                    }

                    QComboBox QAbstractItemView QScrollBar::add-line:vertical,
                    QComboBox QAbstractItemView QScrollBar::sub-line:vertical {
                        height: 0;
                    }

                    QComboBox QAbstractItemView QScrollBar::add-page:vertical,
                    QComboBox QAbstractItemView QScrollBar::sub-page:vertical {
                        background: none;
                    }
                    """)
        opt_row.addWidget(self.cookies_combo)

        opt_row.setContentsMargins(0, 10, 0, 10)
        opt_row.setSpacing(10)
        opt_row.addWidget(self._label("Quality"))
        self.compression_combo = QtWidgets.QComboBox()
        self.compression_combo.addItem("Original — no compression", "Original")
        self.compression_combo.addItem("High — high quality", "High")
        self.compression_combo.addItem("Balanced — recommended", "Balanced")
        self.compression_combo.addItem("Compact — smaller size", "Compact")
        self.compression_combo.addItem("Small — minimum size", "Small")
        self.compression_combo.setStyleSheet("""
                    /* ===== Kotak QComboBox ===== */
                    QComboBox {
                        background-color: #273449;
                        color: #e2e8f0;
                        border: 1px solid #334155;
                        border-radius: 4px;
                        padding: 4px 20px 4px 8px;   /* ruang kanan untuk panah */
                        min-width: 6em;
                    }

                    QComboBox:hover {
                        border: 1px solid #475569;
                        background-color: #2d3b52;
                    }

                    QComboBox:focus {
                        border: 1px solid #3b82f6;
                    }

                    QComboBox:disabled {
                        background-color: #1a2333;
                        color: #64748b;
                        border: 1px solid #263244;
                    }

                    /* ===== Tombol dropdown ===== */
                    QComboBox::drop-down {
                        subcontrol-origin: padding;
                        subcontrol-position: top right;
                        width: 20px;
                        border-left: 1px solid #334155;
                        background-color: #2d3b52;
                        border-top-right-radius: 4px;
                        border-bottom-right-radius: 4px;
                    }

                    QComboBox::drop-down:hover {
                        background-color: #364660;
                    }

                    /* ===== Panah dropdown ===== */
                    QComboBox::down-arrow {
                        /* pakai gambar sendiri, atau biarkan default dengan warna terang */
                        image: url(assets/down_arrow.svg);
                        width: 10px;
                        height: 10px;
                    }

                    QComboBox::down-arrow:disabled {
                        image: url(assets/down_arrow.svg);
                    }

                    /* ===== Teks placeholder (saat editable) ===== */
                    QComboBox[editable="true"] {
                        placeholder-text-color: #64748b;
                    }

                    /* ===== Daftar dropdown (popup item) ===== */
                    QComboBox QAbstractItemView {
                        background-color: #1e293b;
                        color: #e2e8f0;
                        border: 1px solid #334155;
                        border-radius: 4px;
                        selection-background-color: #3b82f6;  /* item terpilih */
                        selection-color: #ffffff;
                        outline: none;                         /* hilangkan dotted focus */
                        padding: 2px;
                    }

                    /* ===== Item di dalam daftar dropdown ===== */
                    QComboBox QAbstractItemView::item {
                        background-color: #1e293b;
                        color: #e2e8f0;
                        border: 1px solid #334155;
                        border-radius: 8px;
                        selection-background-color: #3b82f6;
                        selection-color: #ffffff;
                        outline: none;
                        padding: 4px;
                    }

                    QComboBox QAbstractItemView::item:hover {
                        background-color: #3d3d3d;
                    }

                    QComboBox QAbstractItemView::item:selected {
                        background-color: #4a90d9;
                        color: #ffffff;
                    }

                    /* ===== Scrollbar vertikal di popup (opsional, biar konsisten dark) ===== */
                    QComboBox QAbstractItemView QScrollBar:vertical {
                        background: #2b2b2b;
                        width: 10px;
                        margin: 0;
                        border: none;
                    }

                    QComboBox QAbstractItemView QScrollBar::handle:vertical {
                        background: #555555;
                        min-height: 20px;
                        border-radius: 5px;
                    }

                    QComboBox QAbstractItemView QScrollBar::handle:vertical:hover {
                        background: #6a6a6a;
                    }

                    QComboBox QAbstractItemView QScrollBar::add-line:vertical,
                    QComboBox QAbstractItemView QScrollBar::sub-line:vertical {
                        height: 0;
                    }

                    QComboBox QAbstractItemView QScrollBar::add-page:vertical,
                    QComboBox QAbstractItemView QScrollBar::sub-page:vertical {
                        background: none;
                    }
                    """)
        idx = self.compression_combo.findData(
            cfg["downloader"]["compression_preset"]
        )
        self.compression_combo.setCurrentIndex(max(0, idx))
        self.compression_combo.setMinimumWidth(200)
        opt_row.addWidget(self.compression_combo)
        opt_row.addStretch()
        body.addLayout(opt_row)

        # Checkbox most-played
        cb_row = QHBoxLayout()
        self.most_played_cb = QCheckBox("YT Most Played Segment")
        self.most_played_cb.setObjectName("most_played_cb")
        self.most_played_cb.setStyleSheet("color: #000000; background-color: transparent; font-weight: 600; font-size: 14px;")
        self.most_played_cb.setToolTip(
            "Check YouTube heatmap and download by the most played segment. YouTube only!"
        )
        self.most_played_cb.toggled.connect(self.on_most_played_toggled)
        cb_row.addWidget(self.most_played_cb)
        cb_row.addStretch()
        body.addLayout(cb_row)

        # Progress
        progress_frame = QFrame()
        progress_frame.setObjectName("progressFrame")
        progress_frame.setStyleSheet("""
            border: 1px solid grey;
            border-radius: 8px;
            padding: 8px;
        """)
        pl = QVBoxLayout(progress_frame)
        pl.setContentsMargins(2, 0, 2, 0)
        pl.setSpacing(0)
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setStyleSheet("""border: transparent;""")
        pl.addWidget(self.status_label)
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setMaximumHeight(3)
        pl.addWidget(self.progress_bar)
        self.detail_label = QLabel("Speed: -   |   ETA: -")
        self.detail_label.setObjectName("detailLabel")
        self.detail_label.setStyleSheet("""border: transparent;""")
        pl.addWidget(self.detail_label)
        body.addWidget(progress_frame)

        # Log
        self.label_log = QLabel("Log")
        body.addWidget(self.label_log)

        self.log_output = LogWidget()
        self.log_output.setMaximumHeight(70)
        body.addWidget(self.log_output)

        main_layout.addWidget(frame, stretch=1)

        # ---------------- Footer ----------------
        btn_frame = QFrame()
        btn_frame.setMaximumHeight(70)
        btn_frame.setFrameShape(QFrame.Shape.StyledPanel)
        btn_frame.setFrameShadow(QFrame.Shadow.Sunken)
        btn_frame.setStyleSheet(
            """
            background-color: rgba(255, 255, 255, 0.8);
            padding: 10px;
            border-bottom-left-radius: 8px;
            border-bottom-right-radius: 8px;
            """
        )
        footer = QHBoxLayout(btn_frame)
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(5)

        self.btn_download = QPushButton("Fetch")
        self.btn_download.setStyleSheet("""
            QPushButton {
                background-color: #f59e0b;
                color: #ffffff;
                border: 1px solid #d97706;
                border-bottom: 5px solid #b45309;
                border-radius: 8px;
                padding: 9px 20px;
                font-size: 13px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #fbbf24;
                border-bottom: 5px solid #d97706;
            }

            QPushButton:pressed {
                background-color: #d97706;
                border-bottom: 2px solid #92400e;
                padding-top: 12px;
                padding-bottom: 6px;
            }

            QPushButton:disabled {
                background-color: #78716c;
                color: #d6d3d1;
                border: 1px solid #57534e;
                border-bottom: 5px solid #44403c;
            }
        """)
        self.btn_download.setStyleSheet("""
            background-color: orange; 
            color: black; 
            font-weight: 600; 
            font-size: 12px;""")
        self.btn_download.setMinimumSize(QtCore.QSize(55, 35))
        self.btn_download.setMaximumSize(QtCore.QSize(55, 35))
        self.btn_download.clicked.connect(self.download)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setStyleSheet("font-weight: 600; font-size: 14px;")
        self.btn_cancel.setMaximumSize(QtCore.QSize(85, 35))
        self.btn_cancel.setMinimumSize(QtCore.QSize(85, 35))
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_download)

        self.btn_close = QPushButton("Close")
        self.btn_close.setStyleSheet("font-weight: 600; font-size: 14px; color: #000000;")
        self.btn_close.setMaximumSize(QtCore.QSize(85, 35))
        self.btn_close.setMinimumSize(QtCore.QSize(85, 35))
        self.btn_close.clicked.connect(self.finish_dialog)

        footer.addWidget(self.most_played_cb)
        footer.addStretch()
        url_row.addWidget(self.btn_download)
        footer.addWidget(self.btn_cancel)
        footer.addWidget(self.btn_close)

        main_layout.addWidget(btn_frame)
        self.setLayout(main_layout)

    def _apply_title_bar_style(self):
        self._title_bar.setStyleSheet(
            """
            QWidget {
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                border-color: transparent;
                background-color: rgba(255, 255, 255, 0.9);
                color: black;
                font-size: 14px;
            }
            QLabel { 
                background-color: transparent; 
                padding: 8px; 
                border-radius: 8px;
                margin: 4px;
                }
            QCheckBox { color: #cbd5e1; spacing: 8px; }
            QCheckBox::indicator {
                width: 16px; height: 16px; border-radius: 4px;
                border: 1px solid #475569; background-color: #1e293b;
            }
            QCheckBox::indicator:checked {
                background-color: #0ea5e9; border-color: #0ea5e9;
            }
            QPushButton#titleBarCloseBtn {
                background-color: #ff0000;
                border: none;
                border-radius: 12px;
                color: #ffffff;
                font-size: 14px;
                font-weight: 700;
                padding: 0px;
                margin-right: 5px;
                min-width: 26px; max-width: 26px;
                min-height: 26px; max-height: 26px;
            }
            QPushButton#titleBarCloseBtn:hover { background-color: #ff0000; color: #ffff00; }
            QPushButton#titleBarCloseBtn:pressed { background-color: #273449; }
            QPushButton#winBtn {
                background-color: transparent;
                border: none;
                color: #cbd5e1;
                font-size: 14px;
                font-weight: 700;
                min-width: 46px; max-width: 46px;
                min-height: 36px; max-height: 36px;
            }
            QPushButton#winBtn:hover { background-color: #1e293b; color: #e2e8f0; }
            QPushButton#winBtn:pressed { background-color: #273449; }
            """
        )

    @staticmethod
    def _label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("fieldLabel")
        lbl.setStyleSheet("color: #cbd5e1; background: transparent;")
        return lbl

    # ------------------------------------------------------------- helpers
    def log(self, message: str):
        self.log_output.append_log(message)

    def _set_busy(self, busy: bool, status=None):
        self.btn_download.setEnabled(not busy)
        self.btn_cancel.setEnabled(busy)
        self.btn_close.setEnabled(not busy)
        if status:
            self.status_label.setText(status)

    def has_active_worker(self) -> bool:
        return (
            (self.worker is not None and self.worker.isRunning())
            or (
                self.heatmap_worker is not None
                and self.heatmap_worker.isRunning()
            )
        )

    # ----------------------------------------------------- most-played flow
    def on_most_played_toggled(self, checked: bool):
        if not checked:
            return

        if self.has_active_worker():
            self.most_played_cb.blockSignals(True)
            self.most_played_cb.setChecked(False)
            self.most_played_cb.blockSignals(False)
            return

        url = self.input_url.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "You must enter a URL.")
            self.most_played_cb.setChecked(False)
            return

        self.progress_bar.setValue(0)
        self.detail_label.setText("Heatmap check...")
        self.status_label.setText("URL heatmap check...")
        self.btn_download.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.log("=" * 60)
        self.log(f"Scanning heatmap: {url}")

        self.heatmap_worker = HeatmapCheckWorker(
            url=url,
            cookies_from_browser=self.cookies_combo.currentData(),
        )
        self.heatmap_worker.log_message.connect(self.log)
        self.heatmap_worker.result_ready.connect(self.on_heatmap_checked)
        self.heatmap_worker.start()

    def on_heatmap_checked(self, has_heatmap: bool, segment: dict, error: str):
        self.heatmap_worker = None
        self.btn_download.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.detail_label.setText("Speed: -   |   ETA: -")

        if error:
            cancelled = "canceled" in error.lower()
            self.status_label.setText(
                "Heatmap check is canceled" if cancelled else "Heatmap check failed"
            )
            if not cancelled:
                QMessageBox.warning(self, "URL check failed", error)
            self.most_played_cb.setChecked(False)
            return

        if not has_heatmap:
            self.status_label.setText("Heatmap not found")
            QMessageBox.information(
                self,
                "Heatmap not found",
                "Given URL didn't contain heatmap, "
                "please enter new one!",
                QMessageBox.Ok,
            )
            self.most_played_cb.setChecked(False)
            return

        start_seg = float(segment["start"])
        end_seg = float(segment["end"])
        message = (
            "Are you sure to download most played segment"
            f"{start_seg:.0f}-{end_seg:.0f}?"
        )
        reply = QMessageBox.question(
            self,
            "Most Played Segment Confirmation",
            message,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if reply == QMessageBox.Yes:
            self.start_most_played_download(segment)
        else:
            self.status_label.setText("Ready")
            self.progress_bar.setValue(0)
            self.detail_label.setText("Speed: -   |   ETA: -")
            self.most_played_cb.setChecked(False)

    def start_most_played_download(self, segment: dict):
        if self.has_active_worker():
            return

        browser = self.cookies_combo.currentData()
        preset = self.compression_combo.currentData()

        self.progress_bar.setValue(0)
        self.status_label.setText("Start downloading most played segment...")
        self.detail_label.setText("Speed: -   |   ETA: -")
        self._set_busy(True)
        self.log("=" * 60)
        self.log(
            f"Most Played: {segment['start']:.0f}s–{segment['end']:.0f}s"
        )
        self.log(f"Temporary (tmp) folder: {self.TMP_DIR}")
        self.log(f"Preset output: {preset}")
        self.log(f"Cookie browser: {browser or 'none'}")

        self.worker = MostPlayedDownloadWorker(
            url=self.input_url.text().strip(),
            output_dir=self.TMP_DIR,
            segment=segment,
            compression_preset=preset,
            cookies_from_browser=browser,
        )
        self.worker.progress_changed.connect(self.on_progress)
        self.worker.log_message.connect(self.log)
        self.worker.finished_signal.connect(self.on_finished)
        self.worker.start()

    # -------------------------------------------------------- normal flow
    def download(self):
        url = self.input_url.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "URL must not empty.")
            return

        if self.has_active_worker():
            return

        # Checkbox most-played menjalankan alur cek heatmap sendiri.
        if self.most_played_cb.isChecked():
            return

        browser = self.cookies_combo.currentData()
        self.progress_bar.setValue(0)
        self.status_label.setText("Downloading...")
        self.detail_label.setText("Speed: -   |   ETA: -")
        self.btn_download.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.log("=" * 60)
        self.log(f"Downloading: {url}")
        self.log(f"Temporary (tmp)  folder: {self.TMP_DIR}")
        self.log(f"Preset output: {self.compression_combo.currentData()}")
        self.log(f"Cookie browser: {browser or 'none'}")

        self.worker = ClipCraftDownloadWorker(
            url=url,
            tmp_dir=self.TMP_DIR,
            cookies_from_browser=browser,
        )
        # compression_preset = self.compression_combo.currentData(),
        self.worker.progress_changed.connect(self.on_progress)
        self.worker.log_message.connect(self.log)
        self.worker.finished_signal.connect(self.on_finished)
        self.worker.start()

    def cancel_download(self):
        if self.heatmap_worker and self.heatmap_worker.isRunning():
            self.heatmap_worker.cancel()
            self.status_label.setText("Heatmap check cancelled...")
            self.log("Heatmap check cancel request sent.")
            self.btn_cancel.setEnabled(False)
            return

        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.status_label.setText("Canceling...")
            self.log("Cancel request sent.")
            self.btn_cancel.setEnabled(False)

    # --------------------------------------------------------- callbacks
    def on_progress(self, percent: float, speed: str, eta: str, status: str):
        self.progress_bar.setValue(max(0, min(100, int(percent))))
        self.status_label.setText(status)
        self.detail_label.setText(f"Kecepatan: {speed}   |   ETA: {eta}")

    def on_finished(self, success: bool, info: dict):
        self.btn_download.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.btn_close.setEnabled(True)

        self.worker = None
        # self._reset_most_played()

        if not success:
            self.status_label.setText("Failed / Canceled")
            if info:
                self.log(str(info))
            return

        self.progress_bar.setValue(100)
        self.status_label.setText("Done ✓")
        self.log("-" * 60)

        # Normalisasi info agar kompatibel dengan worker.
        if isinstance(info, dict):
            metadata = info
        elif isinstance(info, str):
            metadata = {"filepath": info}
        else:
            metadata = {}

        self.log(f"Title  : {metadata.get('title', '-')}")
        self.log(f"Site  : {metadata.get('extractor_key', '-')}")

        filepath = self._resolve_output_path(metadata)

        # Jika worker mengembalikan string berupa path.
        if not filepath and isinstance(info, str) and os.path.isfile(info):
            filepath = os.path.abspath(info)

        if filepath:
            self.log(f"File   : {filepath}")

        self.log(f"Folder : {os.path.abspath(self.TMP_DIR)}")
        self.log("-" * 60)

        if not filepath or not os.path.isfile(filepath):
            self.status_label.setText(
                "Downloaded, but file not found."
            )
            QMessageBox.warning(
                self,
                "File not found.",
                "Downloaded, but file not found."
            )
            return

        # Serahkan file hasil download ke video cutter.
        self._downloaded_filepath = filepath
        self._downloaded_info = metadata

        self.download_ready.emit(filepath, metadata)
        self.accept()

    @staticmethod
    def _resolve_output_path(info: dict) -> str | None:
        """Cari path file hasil unduhan dari dict info yt-dlp."""
        if not isinstance(info, dict):
            return None

        # 1. Key standar yt-dlp
        for key in ("filepath", "_filename"):
            p = info.get(key)
            if p and os.path.isfile(p):
                return os.path.abspath(p)

        # 2. requested_downloads (hasil merge bv+ba)
        for item in info.get("requested_downloads") or []:
            for key in ("filepath", "_filename"):
                p = item.get(key)
                if p and os.path.isfile(p):
                    return os.path.abspath(p)

        # 3. entries (playlist — ambil yang pertama)
        for entry in info.get("entries") or []:
            p = DownloadByUrlDialog._resolve_output_path(entry)
            if p:
                return p

        return None

    def finish_dialog(self):
        """Serahkan file hasil download ke CutterPage saat tombol Tutup ditekan."""
        filepath = self._downloaded_filepath
        if filepath and os.path.isfile(filepath):
            self.download_ready.emit(filepath, self._downloaded_info)  # ← 2 argumen
            self.accept()
            return
        self.reject()

    def _reset_most_played(self):
        if self.most_played_cb.isChecked():
            self.most_played_cb.setChecked(False)

    def request_cancel(self):
        """Dipanggil saat dialog ditutup (reject/close) agar worker berhenti bersih."""
        if self.heatmap_worker and self.heatmap_worker.isRunning():
            self.heatmap_worker.cancel()
            self.heatmap_worker.wait(2000)
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(2000)

    # ------------------------------------------------------- window drag
    def eventFilter(self, obj, event):
        if obj is not None and event.type() == QtCore.QEvent.Type.MouseButtonPress:
            if event.button() == QtCore.Qt.MouseButton.LeftButton:
                self.windowHandle().startSystemMove()
                return True
        return super().eventFilter(obj, event)

    def closeEvent(self, event):
        self.request_cancel()
        super().closeEvent(event)

    def reject(self):
        self.request_cancel()
        super().reject()

class FileDropFrame(QFrame):
    """QFrame yang menerima drag & drop file dari OS lalu memanggil callback."""
    files_dropped = QtCore.Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._parent = parent
        self._normal_style = ""
        self._hover_style = (
            "QFrame#editorContainer {"
            " background-color: #1a1a1a;"
            " border-radius: 12px;"
            " border: 2px solid #4caf50;"
            "}"
        )

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            # hanya terima kalau ada file video valid
            ok = any(
                os.path.isfile(u.toLocalFile())
                for u in event.mimeData().urls()
                if u.toLocalFile()
            )
            if ok:
                event.acceptProposedAction()
                self._apply_hover(True)
                return
        event.ignore()

    def dragLeaveEvent(self, event):
        self._apply_hover(False)

    def dropEvent(self, event):
        self._apply_hover(False)
        paths = [
            u.toLocalFile()
            for u in event.mimeData().urls()
            if u.toLocalFile() and os.path.isfile(u.toLocalFile())
        ]
        if paths:
            self.files_dropped.emit(paths)
            event.acceptProposedAction()
        else:
            event.ignore()

    def _apply_hover(self, hover: bool):
        if hover:
            self.setStyleSheet(self._hover_style)
        else:
            # kembalikan style semula
            self.setStyleSheet("""
                #editorContainer {
                    background-color: #1a1a1a;
                    border-radius: 12px;
                    border: 1px solid #333;
                }
            """)

class CutterPage(QWidget):
    navigate_to_menu = QtCore.Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker = None
        # self.url_download_worker = DownloadWorker()
        self.thumb_worker: ThumbnailWorker | None = None
        self._duration = 0.0
        self._video_path = ""

        self._process_text = "Ready"
        self._thumb_text = "Thumbnail 0/0 thumbnail ready"

        self._preview_timer = QTimer()
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(30)
        self._preview_timer.timeout.connect(self._update_preview_frame)
        self._pending_preview_time = 0.0

        self._auto_stop_end: float | None = None

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        self.setMinimumSize(0, 0)

        self._build_ui()
        self._wire_preview()

        self.timeline.setMinimumHeight(170)
        self.timeline.text_double_click.connect(self._on_text_double_click)

    def _on_text_double_click(self, text_id: int):
        item = next((t for t in self.timeline.texts() if t.id == text_id), None)
        if item is None:
            return
        dlg = TextEditDialog(item, self)
        if dlg.exec() == QDialog.Accepted:
            if dlg.was_deleted():
                self.timeline.remove_text(text_id)
                return
            r = dlg.result_item()
            self.timeline.update_text(
                text_id,
                text=r.text,
                font_size=r.font_size,
                color=r.color,
                x_ratio=r.x_ratio,
                y_ratio=r.y_ratio,
                bg_enabled=r.bg_enabled,
                bg_color=r.bg_color,
                bg_opacity=r.bg_opacity,
            )

    def _add_text_at_playhead(self):
        if self.timeline.duration <= 0:
            return
        start = self.timeline.playhead_seconds()
        dur = self.timeline.DEFAULT_TEXT_DURATION
        end = min(start + dur, self.timeline.duration)
        if end - start < self.timeline.MIN_TEXT_DURATION:
            start = max(0.0, end - self.timeline.MIN_TEXT_DURATION)
        item = TextItem(
            text="New text",
            start_sec=start,
            end_sec=end,
            x_ratio=0.5,
            y_ratio=0.8,
            font_size=48,
            color="#000000",
        )
        self.timeline.add_text(item)

    # ---------- wiring ----------
    def _wire_preview(self):
        pw = self.preview_widget
        pw.play_clicked.connect(self._on_play_preview_clicked)
        pw.position_changed.connect(self._on_player_position)
        pw.duration_changed.connect(self.timeline.set_duration)

        self.timeline.seek_requested.connect(pw.seek)
        self.timeline.range_dragging.connect(self._on_range_dragging)

        self.timeline.texts_changed.connect(
            lambda: self.preview_widget.set_texts(self.timeline.texts())
        )
        self.preview_widget.set_playhead(self.timeline.playhead_seconds())

    def _on_player_position(self, sec: float):
        self.timeline.set_playhead(sec)
        if self._auto_stop_end is not None and sec >= self._auto_stop_end:
            end = self._auto_stop_end
            self._auto_stop_end = None
            self.preview_widget.pause()
            self.timeline.set_playhead(end)

    def _on_range_dragging(self, handle: str, start_sec: float, end_sec: float):
        if not self.preview_widget.is_playing():
            return
        if handle == "start":
            self._auto_stop_end = end_sec
            self.preview_widget.seek_while_playing(start_sec)
        elif handle == "end":
            self._auto_stop_end = None
            self.preview_widget.pause()

    def _on_play_preview_clicked(self):
        if self.preview_widget.is_playing():
            self._auto_stop_end = None
            self.preview_widget.pause()
            return

        self._auto_stop_end = self.timeline.end_seconds()
        pos = self.preview_widget.position()
        start = self.timeline.start_seconds()
        end = self.timeline.end_seconds()
        if pos < start or pos >= end:
            self.preview_widget.play_from(start)
        else:
            self.preview_widget.play()

    def refresh_settings(self):
        cfg = load_config()
        cutter_cfg = cfg.get("cutter", {})

        self.reencode_cb.setChecked(
            cutter_cfg.get("re_encode", False)
        )

        self.watermark_cb.setChecked(
            cutter_cfg.get("add_watermark", False)
        )

    # ---------- UI ----------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 10, 20, 10)
        root.setSpacing(8)

        header = QLabel("Video Cutter")
        header.setObjectName("header")
        root.addWidget(header, stretch=0)

        content_row = QHBoxLayout()
        content_row.setSpacing(4)

        # toolbar
        self.toolbar = QToolBar()
        self.toolbar.setIconSize(QSize(32, 32))
        self.toolbar.setOrientation(Qt.Vertical)
        self.toolbar.setMinimumWidth(40)  # lebar toolbar
        self.toolbar.setMinimumHeight(490)  # beri tinggi supaya tidak runtuh
        self.toolbar.setMovable(False)
        self.toolbar.setStyleSheet("""
            QToolBar {
                background: transparent;
                border: none;
                spacing: 4px;
                padding: 0;
            }
            QToolButton {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2f4a63,
                    stop:1 #233648
                );
                border-top: px solid #3f6280;
                border-left: 2px solid #2b3f54;
                border-right: 2px solid #1b2a39;
                border-bottom: 2px solid #14202b;
                border-radius: 8px;
                padding: 0;
                color: #f1f5f9;
                font-size: 24px;
                min-width: 38px;
                max-width: 38px;
                min-height: 38px;
                max-height: 38px;
            }
            QToolButton:hover {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3b5c7a,
                    stop:1 #2a4560
                );
                border-top: 1px solid #5b86a8;
                border-bottom: 2px solid #16232f;
            }
            QToolButton:pressed {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a2a38,
                    stop:1 #263a4d
                );
                border-top: 2px solid #0f1922;
                border-bottom: 1px solid #2f4a63;
            }
            QToolButton:disabled {
                background-color: #1c2833;
                border-top: 1px solid #263646;
                border-left: 1px solid #22303e;
                border-right: 1px solid #18232e;
                border-bottom: 2px solid #121a22;
                color: #5a7186;
            }
        """)

        self.toolbar.addSeparator()
        self.act_cut = self._make_action("🎬", "Start video cutting")
        self.act_cut.triggered.connect(self.start_cut)
        self.toolbar.addAction(self.act_cut)

        self.act_source = self._make_action("📂", "Cut from file")
        self.act_source.triggered.connect(self.browse_file)
        self.toolbar.addAction(self.act_source)

        self.act_url = self._make_action("🌍", "Cut from URL")
        self.act_url.triggered.connect(self.browse_url)
        self.toolbar.addAction(self.act_url)
        self.toolbar.addSeparator()

        self.act_compress = self._make_action("️📦", "Compress video file")
        self.act_compress.triggered.connect(lambda: self.navigate_to_menu.emit(1))
        self.toolbar.addAction(self.act_compress)
        self.toolbar.addSeparator()

        self.act_reset = self._make_action("🕙", "Reset segment to 0 – duration")
        self.act_reset.triggered.connect(self._reset_range)
        self.toolbar.addAction(self.act_reset)

        self.act_add_text = self._make_action("+t", "Add text at playhead position")
        self.act_add_text.setIcon(QIcon("./assets/text.svg"))
        self.act_add_text.triggered.connect(self._add_text_at_playhead)
        self.toolbar.addAction(self.act_add_text)

        self.act_clear_texts = self._make_action("🗑t", "Clear all texts in timeline")
        self.act_clear_texts.setIcon(QIcon("./assets/clear_text.svg"))
        self.act_clear_texts.triggered.connect(self._clear_all_texts)
        self.toolbar.addAction(self.act_clear_texts)
        self.toolbar.addSeparator()

        self.act_cancel = self._make_action("✖", "Cancel process immediately")
        self.act_cancel.setIcon(QIcon("./assets/cancel-process.svg"))
        self.act_cancel.triggered.connect(self.cancel_cut)
        self.act_cancel.setEnabled(False)
        self.toolbar.addAction(self.act_cancel)
        self.toolbar.addSeparator()

        self.act_clear_log = self._make_action("🗑", "Clear workspace")
        self.act_clear_log.setIcon(QIcon("./assets/clear-workspace.svg"))
        self.act_clear_log.triggered.connect(lambda: self.log_output.clear())
        self.act_clear_log.triggered.connect(lambda : self._on_clear_all())

        # editor container
        editor_container = FileDropFrame()
        editor_container.setObjectName("editorContainer")
        editor_container.setStyleSheet("""
            #editorContainer {
                background-color: #1a1a1a;
                border-radius: 12px;
                border: 1px solid #333;
            }
        """)
        editor_container.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        editor_container.setMinimumSize(0, 0)

        editor_layout = QVBoxLayout(editor_container)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        editor_layout.setSpacing(0)

        self.file_label = QLabel("No selected files")
        self.file_label.setObjectName("sourceFileLabel")
        self.file_label.setWordWrap(True)
        self.file_label.setFixedHeight(50)
        self.file_label.setContentsMargins(12, 10, 12, 6)
        self.file_label.setStyleSheet("""
            #sourceFileLabel {
                color: #e0e0e0;
                font-size: 12px;
                font-weight: 300;
                background: transparent;
                text-align: left;
            }
        """)
        self.file_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        editor_layout.addWidget(
            self.file_label, stretch=0, alignment=Qt.AlignmentFlag.AlignTop
        )

        self.preview_widget = VideoPreviewWidget()
        self.preview_widget.setMinimumHeight(200)
        self.preview_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        editor_layout.addWidget(self.preview_widget, stretch=4)

        self.timeline = TimelineWidget()
        self.timeline.range_changed.connect(self._on_timeline_range_changed)
        self.timeline.scrub_moved.connect(self._on_scrub_moved)
        self.timeline.seek_requested.connect(self._on_seek_requested)
        self.timeline.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        editor_layout.addWidget(self.timeline, stretch=1)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(1)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #2a2a2a;
                border: none;
                border-radius: 2px;
            }
            QProgressBar::chunk {
                background-color: #4caf50;
                border-radius: 2px;
            }
        """)
        editor_layout.addWidget(self.progress_bar, stretch=0)

        content_row.addWidget(editor_container, stretch=1)
        content_row.addWidget(self.toolbar, stretch=0)

        root.addLayout(content_row, stretch=1)

        # baris atas: start | end | stretch | status
        top_row = QHBoxLayout()
        top_row.setSpacing(6)

        self.start_input = QLineEdit()
        self.start_input.setPlaceholderText("0:00.00")
        self.start_input.setMaximumWidth(110)
        self.start_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.start_input.setStyleSheet("font-weight: 500; font-size: 16px;")
        self.start_input.editingFinished.connect(self._on_start_edit)
        top_row.addWidget(self.start_input)

        self.end_input = QLineEdit()
        self.end_input.setPlaceholderText("0:00.00")
        self.end_input.setMaximumWidth(110)
        self.end_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.end_input.setStyleSheet("font-weight: 500;  font-size: 16px;")
        self.end_input.editingFinished.connect(self._on_end_edit)
        top_row.addWidget(self.end_input)
        top_row.addStretch(1)

        self.thumb_status = QLabel(
            f"{self._process_text} | {self._thumb_text}"
        )
        self.thumb_status.setObjectName("detailLabel")
        top_row.addWidget(self.thumb_status, stretch=0)

        root.addLayout(top_row)

        self.reencode_cb = QCheckBox(
            "Re-encode frame-by-frame for acuracy - slightly slower"
        )
        self.watermark_cb = QCheckBox(
            "Add watermark in video"
        )

        root.addWidget(self.reencode_cb, stretch=0)
        root.addWidget(self.watermark_cb, stretch=1)

        self.refresh_settings()

        foot_frame = QFrame()
        foot_row = QVBoxLayout(foot_frame)
        foot_row.setContentsMargins(0,0,0,0)
        foot_row.setSpacing(0)

        foot_lv1_frame = QFrame()
        foot_lv1_row = QHBoxLayout(foot_lv1_frame)
        foot_lv1_row.addWidget(self._label("Log"), stretch=1)

        clear_log_btn = QPushButton()
        clear_log_btn.setIcon(QIcon("assets/clear_log.svg"))
        clear_log_btn.setToolTip("Clear log")
        clear_log_btn.setIconSize(QSize(24, 24))
        clear_log_btn.setFixedSize(32, 32)
        clear_log_btn.clicked.connect(lambda : self.log_output.clear())
        foot_lv1_row.addWidget(clear_log_btn, stretch=0)

        foot_row.addWidget(foot_lv1_frame)

        self.log_output = LogWidget()
        self.log_output.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.log_output.setMaximumHeight(500)

        foot_row.addWidget(foot_lv1_frame)
        foot_row.addWidget(self.log_output)

        root.addWidget(foot_frame)

        self.editor_container = editor_container
        self.editor_container.files_dropped.connect(self._on_files_dropped)

    def _on_clear_all(self):
        self.preview_widget.clear()
        self.timeline.clear_texts()
        self.timeline.clear_thumbnails()
        self.timeline.set_range(0.0, 0.0)
        self.start_input.setText("0:00.00")
        self.end_input.setText("0:00.00")
        self.timeline.update()

    def _on_files_dropped(self, paths: list[str]):
        """Dipanggil saat user drop file dari OS ke editor area."""
        if not paths:
            return

        path = paths[0]  # ambil file pertama
        if len(paths) > 1:
            self.log(f"Multiple files dropped, using first: {os.path.basename(path)}")

        # validasi ekstensi (opsional tapi disarankan)
        ext = os.path.splitext(path)[1].lower()
        allowed = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".ts"}
        if ext not in allowed:
            QMessageBox.warning(
                self,
                "Unsupported file",
                f"Ekstensi '{ext or '(none)'}' bukan video yang didukung.\n"
                f"Didukung: {', '.join(sorted(allowed))}",
            )
            return

        # logic sama seperti browse_file: konfirmasi hapus text
        if self.timeline.texts():
            ans = QMessageBox.question(
                self,
                "Confirmation",
                "To open new source, all text will be deleted. Continue?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if ans != QMessageBox.Yes:
                return
            self.timeline.clear_texts()

        self.log(f"Dropped file: {path}")
        self.load_video(path)

    def _make_action(self, text: str, tooltip: str):
        act = self.toolbar.addAction(text)
        act.setToolTip(tooltip)
        return act

    @staticmethod
    def _label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("fieldLabel")
        return lbl

    @staticmethod
    def _open_folder(path: str):
        try:
            if not path or not os.path.isdir(path):
                return
            if os.name == "nt":
                os.startfile(path)
            elif sys.platform == "darwin":
                os.system(f'open "{path}"')
            else:
                os.system(f'xdg-open "{path}"')
        except Exception:
            pass

    # ---------- Compress file -------
    def compress_file(self):
        self.navigate_to_menu.connect(self._navigate_to_menu)

    # ---------- file ----------
    def browse_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Video",
            "",
            "Video type (*.mp4 *.mkv *.avi *.mov *.webm *.flv *.ts);;All Files (*)",
        )

        if not path:
            return

        if self.timeline.texts():
            ans = QMessageBox.question(
                self,
                "Confirmation",
                "To open new source, all text will be deleted. Continue?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if ans != QMessageBox.Yes:
                return
            self.timeline.clear_texts()

        self.load_video(path)

    def browse_url(self):
        dialog = DownloadByUrlDialog()
        dialog.download_ready.connect(self.load_downloaded_video)
        dialog.exec()

    def load_downloaded_video(self, filepath: str):
        if not filepath or not os.path.isfile(filepath):
            QMessageBox.warning(
                self,
                "Confirmation",
                "To open new source, all text will be deleted. Continue?"
            )
            return

        if self.timeline.texts():
            ans = QMessageBox.question(
                self,
                "Confirmation",
                "To open new source, all text will be deleted. Continue?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if ans != QMessageBox.Yes:
                return
            self.timeline.clear_texts()

        self.load_video(filepath)

    def load_video(self, path: str):
        """Memuat video ke preview, timeline, dan thumbnail worker."""
        if not path or not os.path.isfile(path):
            QMessageBox.warning(
                self,
                "Invalid File",
                "File not found."
            )
            return

        self._video_path = os.path.abspath(path)
        self.file_label.setText(self._video_path)

        self.log("=" * 60)
        self.log(f"Source: {self._video_path}")

        if self.thumb_worker and self.thumb_worker.isRunning():
            self.thumb_worker.cancel()
            self.thumb_worker.wait(1000)
        self.thumb_worker = None

        self.timeline.clear_thumbnails()
        self.preview_widget.clear()

        try:
            dur, _, has_video = probe_media(self._video_path)
        except Exception as exc:
            self.file_label.setText(
                f"Source: {self._video_path} — probing fail ({exc})"
            )
            self._duration = 0.0
            self.timeline.set_duration(0.0)
            return

        if not has_video:
            self.file_label.setText(
                f"Source: {self._video_path} — file don't have streamed video"
            )
            self._duration = 0.0
            self.timeline.set_duration(0.0)
            return

        self._duration = dur
        self.timeline.set_range(0.0, dur)
        self.start_input.setText(_fmt_time(0.0))
        self.end_input.setText(_fmt_time(dur))

        self.preview_widget.load(self._video_path)

        from core import thumbnails

        times = thumbnails.plan_thumbnail_times(dur)
        self.timeline.set_thumbnails_count(len(times))
        self._update_thumb_status(f"Loading 0/{len(times)} thumbnail(s)")

        self.thumb_worker = ThumbnailWorker(
            self._video_path, dur, len(times)
        )
        self.thumb_worker.thumbnail_ready.connect(self._on_thumbnail_ready)
        self.thumb_worker.finished_signal.connect(self._on_thumbnails_done)
        self.thumb_worker.start()

        self._request_preview_update(0.0)

    def _clear_all_texts(self):
        if not self.timeline.texts():
            return
        ans = QMessageBox.question(
            self,
            "Confirmation",
            "Delete all text in timeline?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if ans != QMessageBox.Yes:
            return
        self.timeline.clear_texts()
        self.log("All texts deleted.")

    # ---------- thumbnail callbacks ----------
    def _on_thumbnail_ready(self, index: int, image):
        self.timeline.set_thumbnail_at(index, image)
        loaded = self.timeline.loaded_thumbnail_count()
        total = self.timeline.thumbnail_count()
        self._update_thumb_status(f"Loading {loaded}/{total} thumbnail(s)")
        if index == 0:
            self.preview_widget.set_thumbnail(image)

    def _on_thumbnails_done(self, success: bool, message: str):
        self._update_thumb_status(f"Thumbnail {message}")
        self.thumb_worker = None

    # ---------- status ----------
    def _set_process_text(self, text: str):
        self._process_text = text or "-"
        self.thumb_status.setText(
            f"{self._process_text} | {self._thumb_text}"
        )

    def _update_thumb_status(self, thumbnail_text: str):
        self._thumb_text = thumbnail_text
        self.thumb_status.setText(
            f"{self._process_text} | {self._thumb_text}"
        )

    # ---------- preview / timeline ----------
    def _on_scrub_moved(self, seconds: float):
        self.preview_widget.set_time_info(seconds, self._duration)
        self._pending_preview_time = seconds
        self._preview_timer.start()

    def _on_seek_requested(self, seconds: float):
        self.preview_widget.set_time_info(seconds, self._duration)

    def _request_preview_update(self, seconds: float):
        self._pending_preview_time = seconds
        self.preview_widget.set_time_info(seconds, self._duration)
        self._preview_timer.start()

    def _update_preview_frame(self):
        if self._duration <= 0:
            return
        pix = self.timeline.thumbnail_nearest(self._pending_preview_time)
        if not pix.isNull():
            self.preview_widget.show_frame(pix.toImage())

    def _on_timeline_range_changed(self, start: float, end: float):
        self.start_input.blockSignals(True)
        self.end_input.blockSignals(True)
        self.start_input.setText(_fmt_time(start))
        self.end_input.setText(_fmt_time(end))
        self.start_input.blockSignals(False)
        self.end_input.blockSignals(False)

        if self.preview_widget.is_playing():
            if self._auto_stop_end is None or abs(end - self._auto_stop_end) > 1e-3:
                self._auto_stop_end = None
                self.preview_widget.pause()

    def _on_start_edit(self):
        try:
            val = _parse_time(self.start_input.text())
        except ValueError:
            self.start_input.setText(_fmt_time(self.timeline.start_seconds()))
            return
        self.timeline.set_range(val, self.timeline.end_seconds())
        self._on_timeline_range_changed(
            self.timeline.start_seconds(), self.timeline.end_seconds()
        )

    def _on_end_edit(self):
        try:
            val = _parse_time(self.end_input.text())
        except ValueError:
            self.end_input.setText(_fmt_time(self.timeline.end_seconds()))
            return
        self.timeline.set_range(self.timeline.start_seconds(), val)
        self._on_timeline_range_changed(
            self.timeline.start_seconds(), self.timeline.end_seconds()
        )

    def _reset_range(self):
        self.timeline.set_range(0.0, self._duration)
        self._on_timeline_range_changed(0.0, self._duration)

    # ---------- logging ----------
    def log(self, msg: str):
        self.log_output.append_log(msg)

    # ---------- cut ----------
    def start_cut(self):
        src = self._video_path or ""
        if not src or not os.path.isfile(src):
            QMessageBox.warning(self, "Warning", "Select a valid video.")
            return
        if self.worker and self.worker.isRunning():
            return

        start = self.timeline.start_seconds()
        end = self.timeline.end_seconds()
        if end <= start:
            QMessageBox.warning(self, "Time!!", "Ending time must  > starting time.")
            return

        self.outdir = ensure_cut_dir()
        self.log(f"Output: {self.outdir}")

        texts = self.timeline.texts()
        has_texts = bool(texts)

        self.progress_bar.setValue(0)
        self._set_process_text("Start cutting...")
        self.act_cut.setEnabled(False)
        self.act_cancel.setEnabled(True)
        self.log("-" * 40)
        self.log(f"Range : {_fmt_time(start)} → {_fmt_time(end)}")

        if has_texts:
            self.log(
                f"Mode  : text burn-in ({len(texts)} item) — re-encode forced"
            )
            self.worker = TextBurnInWorker(
                input_path=src,
                output_dir=self.outdir,
                start_sec=start,
                end_sec=end,
                texts_as_dict=[t.to_dict() for t in texts],
            )
        else:
            self.log(
                f"Mode  : {'re-encode' if self.reencode_cb.isChecked() else 'copy'}"
            )
            self.worker = CutterWorker(
                input_path=src,
                output_dir=self.outdir,
                start_sec=start,
                end_sec=end,
                reencode=self.reencode_cb.isChecked(),
            )

        self.worker.progress_changed.connect(self.on_progress)
        self.worker.log_message.connect(self.log)
        self.worker.finished_signal.connect(self.on_finished)
        self.worker.start()

    def cancel_cut(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self._set_process_text("Canceling...")
            self.log("Cancel request sent.")
            self.act_cancel.setEnabled(False)

    def on_progress(self, percent: float, speed: str, eta: str, status: str):
        self.progress_bar.setValue(int(percent))
        self._set_process_text(status)

    def on_finished(self, success: bool, message: str):
        if success:
            self.log(f"Cutting completed: {message}")
            if self.watermark_cb.isChecked():
                self.worker = LogoBurnInWorker(
                    input_path=message,
                    output_dir=self.outdir,
                    logo_path="assets/clip_craft_square.png",
                    logo_width_ratio=0.25,
                    position="top-right",
                    margin=30,
                    opacity=0.5,
                )

                self.worker.progress_changed.connect(self.on_progress)
                self.worker.log_message.connect(self.log)
                self.worker.finished_signal.connect(self.on_logo_finished)

                self._set_process_text("Adding logo...")
                self.worker.start()

        else:
            self.act_cut.setEnabled(True)
            self.act_cancel.setEnabled(False)
            self._set_process_text("Failed / Canceled")
            self.log(f"Failed: {message}")
            self.worker = None

    def on_logo_finished(self, success: bool, message: str):
        self.act_cut.setEnabled(True)
        self.act_cancel.setEnabled(False)

        if success:
            self.progress_bar.setValue(100)
            self._set_process_text("Done ✓")
            self.log(f"Saved to: {message}")
        else:
            self._set_process_text("Logo processing failed")
            self.log(f"Logo error: {message}")

        self.worker = None

    def has_active_worker(self) -> bool:
        return (
            (self.worker is not None and self.worker.isRunning())
            or (self.thumb_worker is not None and self.thumb_worker.isRunning())
        )

    def request_cancel(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(2000)
        if self.thumb_worker and self.thumb_worker.isRunning():
            self.thumb_worker.cancel()
            self.thumb_worker.wait(2000)