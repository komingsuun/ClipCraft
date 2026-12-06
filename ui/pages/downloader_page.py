import os

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton,
    QVBoxLayout, QWidget, QSizePolicy,
)

from core.common import STYLESHEET
from core.downloader import COOKIE_BROWSERS
from core.workers import DownloadWorker
from core.segment_workers import HeatmapCheckWorker, MostPlayedDownloadWorker
from core.config import load_config
from ui.widgets.log_widget import LogWidget


class DownloaderPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        cfg = load_config()
        self.worker = None
        self.heatmap_worker = None
        self.setStyleSheet(STYLESHEET)
        self.output_dir = cfg["paths"]["download_dir"] or os.getcwd()
        self._build_ui()

        self.folder_input.setText(self.output_dir)
        idx = self.cookies_combo.findData(cfg["downloader"]["cookies_browser"])
        self.cookies_combo.setCurrentIndex(max(0, idx))
        idx = self.compression_combo.findData(cfg["downloader"]["compression_preset"])
        self.compression_combo.setCurrentIndex(max(0, idx))
        self.noplaylist_cb.setChecked(bool(cfg["downloader"]["noplaylist"]))

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 10, 20, 10)
        root.setSpacing(16)

        header = QLabel("Video Downloader")
        header.setObjectName("header")
        root.addWidget(header)
        subtitle = QLabel("Download from YT or any social media's video")
        subtitle.setObjectName("subtitle")
        root.addWidget(subtitle)

        root.addWidget(self._label("Video URL"))
        self.url_input = QLineEdit()
        self.url_input.setStyleSheet("""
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

        self.url_input.setPlaceholderText("https://www.youtube.com/watch?v=...")
        self.url_input.returnPressed.connect(self.start_download)
        root.addWidget(self.url_input)

        root.addWidget(self._label("Output folder"))

        folder_row = QHBoxLayout()
        folder_row.setSpacing(6)
        self.folder_input = QLineEdit(self.output_dir)
        self.folder_input.setReadOnly(True)
        self.folder_input.setStyleSheet("""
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
        folder_row.addWidget(self.folder_input)
        browse_btn = QPushButton("📁")
        browse_btn.setToolTip("Buka file browser")
        browse_btn.setStyleSheet("""
            /* ===== Tombol Normal ===== */
            QPushButton {
                font-size: 24px; border: transparent; 
                background-color: #273449;
                color: #e2e8f0;
                border-radius: 4px;
                padding: 4px 4px;
                min-width: 1em;
                min-height: 22px;
            }
        
            QPushButton:hover {
                background-color: #2d3b52;
                border: 1px solid #475569;
            }
        
            QPushButton:pressed {
                background-color: #1e293b;
                border: 1px solid #3b82f6;
            }
        
            QPushButton:focus {
                border: 1px solid #3b82f6;
                outline: none;
            }
        
            QPushButton:checked {
                background-color: #2d3b52;
                border: 1px solid #3b82f6;
                color: #ffffff;
            }
        
            QPushButton:disabled {
                background-color: #1a2333;
                color: #64748b;
                border: 1px solid #263244;
            }
        
            /* ===== Varian Primary (opsional, tombol aksi utama) ===== */
            QPushButton[class="primary"] {
                background-color: #3b82f6;
                color: #ffffff;
                border: 1px solid #3b82f6;
            }
            QPushButton[class="primary"]:hover {
                background-color: #4a90d9;
                border: 1px solid #4a90d9;
            }
            QPushButton[class="primary"]:pressed {
                background-color: #2563eb;
                border: 1px solid #2563eb;
            }
        
            /* ===== Varian Danger (opsional, tombol hapus/batal) ===== */
            QPushButton[class="danger"] {
                background-color: #7f1d1d;
                color: #fecaca;
                border: 1px solid #991b1b;
            }
            QPushButton[class="danger"]:hover {
                background-color: #991b1b;
                border: 1px solid #b91c1c;
            }
            QPushButton[class="danger"]:pressed {
                background-color: #6b1717;
                border: 1px solid #7f1d1d;
            }
        """)
        browse_btn.clicked.connect(self.choose_folder)
        folder_row.addWidget(browse_btn)
        root.addLayout(folder_row)

        options_row = QHBoxLayout()
        self.noplaylist_cb = QCheckBox("Only download 1 video (noplaylist)")
        self.noplaylist_cb.setChecked(True)
        options_row.addWidget(self.noplaylist_cb)

        self.most_played_cb = QCheckBox("Most played segment")
        self.most_played_cb.setToolTip(
            "Check the YT heatmap and download most played segment. YouTube only!"
        )
        self.most_played_cb.toggled.connect(self.on_most_played_toggled)
        options_row.addWidget(self.most_played_cb)
        options_row.addStretch()
        root.addLayout(options_row)

        cookies_row = QHBoxLayout()
        cookies_row.addWidget(self._label("Cookie from Browser"))
        self.cookies_combo = QComboBox()
        for label, value in COOKIE_BROWSERS:
            self.cookies_combo.addItem(label, value)
        self.cookies_combo.setMinimumWidth(200)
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
        cookies_row.addWidget(self.cookies_combo)
        note = QLabel(
            "Sometime you need to login to get the content'."
        )
        note.setObjectName("detailLabel")
        cookies_row.addWidget(note)
        cookies_row.addStretch()
        root.addLayout(cookies_row)

        comp_row = QHBoxLayout()
        comp_row.addWidget(self._label("Video output quality"))
        self.compression_combo = QComboBox()
        self.compression_combo.addItem("Original — no compression", "Original")
        self.compression_combo.addItem("High — high qualit", "High")
        self.compression_combo.addItem("Balanced — recommended", "Balanced")
        self.compression_combo.addItem("Compact — smaller size", "Compact")
        self.compression_combo.addItem("Small — minimum size", "Small")
        self.compression_combo.setCurrentIndex(2)
        self.compression_combo.setMinimumWidth(250)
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
        comp_row.addWidget(self.compression_combo)
        comp_row.addStretch()
        root.addLayout(comp_row)

        cnote = QLabel(
            "Maintain audio. Video processor needs FFmpeg."
        )
        cnote.setObjectName("detailLabel")
        root.addWidget(cnote)

        progress_frame = QFrame()
        progress_frame.setObjectName("progressFrame")
        pl = QVBoxLayout(progress_frame)
        pl.setContentsMargins(14, 12, 14, 12)
        pl.setSpacing(4)
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("statusLabel")
        pl.addWidget(self.status_label)
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setMaximumHeight(2)
        pl.addWidget(self.progress_bar)
        self.detail_label = QLabel("Speed: -   |   ETA: -")
        self.detail_label.setObjectName("detailLabel")
        pl.addWidget(self.detail_label)

        btn_frm = QFrame()
        btn_frm.setStyleSheet("background-color: transparent;")
        btn_row = QHBoxLayout(btn_frm)
        btn_row.setContentsMargins(0,0,0,0)
        btn_row.setSpacing(8)
        btn_row.addStretch()
        self.download_btn = QPushButton("Start")
        self.download_btn.setStyleSheet("""
            /* ===== Tombol Normal ===== */
            QPushButton {
                background-color: #273449;
                color: #e2e8f0;
                border: transparent;
                border-radius: 4px;
                min-width: 1em;
                min-height: 22px;
                max-height: 22px;
            }
        
            QPushButton:hover {
                background-color: #2d3b52;
                border: 1px solid #475569;
            }
        
            QPushButton:pressed {
                background-color: #1e293b;
                border: 1px solid #3b82f6;
            }
        
            QPushButton:focus {
                border: 1px solid #3b82f6;
                outline: none;
            }
        
            QPushButton:checked {
                background-color: #2d3b52;
                border: 1px solid #3b82f6;
                color: #ffffff;
            }
        
            QPushButton:disabled {
                background-color: #1a2333;
                color: #64748b;
                border: 1px solid #263244;
            }
        
            /* ===== Varian Primary (opsional, tombol aksi utama) ===== */
            QPushButton[class="primary"] {
                background-color: #3b82f6;
                color: #ffffff;
                border: 1px solid #3b82f6;
            }
            QPushButton[class="primary"]:hover {
                background-color: #4a90d9;
                border: 1px solid #4a90d9;
            }
            QPushButton[class="primary"]:pressed {
                background-color: #2563eb;
                border: 1px solid #2563eb;
            }
        
            /* ===== Varian Danger (opsional, tombol hapus/batal) ===== */
            QPushButton[class="danger"] {
                background-color: #7f1d1d;
                color: #fecaca;
                border: 1px solid #991b1b;
            }
            QPushButton[class="danger"]:hover {
                background-color: #991b1b;
                border: 1px solid #b91c1c;
            }
            QPushButton[class="danger"]:pressed {
                background-color: #6b1717;
                border: 1px solid #7f1d1d;
            }
        """)
        # self.download_btn.setObjectName("primaryBtn")
        self.download_btn.clicked.connect(self.start_download)
        btn_row.addWidget(self.download_btn)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setStyleSheet("""
            /* ===== Tombol Normal ===== */
            QPushButton {
                background-color: #273449;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 4px;
                min-width: 1em;
                min-height: 22px;
            }
        
            QPushButton:hover {
                background-color: #2d3b52;
                border: 1px solid #475569;
            }
        
            QPushButton:pressed {
                background-color: #1e293b;
                border: 1px solid #3b82f6;
            }
        
            QPushButton:focus {
                border: 1px solid #3b82f6;
                outline: none;
            }
        
            QPushButton:checked {
                background-color: #2d3b52;
                border: 1px solid #3b82f6;
                color: #ffffff;
            }
        
            QPushButton:disabled {
                background-color: #1a2333;
                color: #64748b;
                border: 1px solid #263244;
            }
        
            /* ===== Varian Primary (opsional, tombol aksi utama) ===== */
            QPushButton[class="primary"] {
                background-color: #3b82f6;
                color: #ffffff;
                border: 1px solid #3b82f6;
            }
            QPushButton[class="primary"]:hover {
                background-color: #4a90d9;
                border: 1px solid #4a90d9;
            }
            QPushButton[class="primary"]:pressed {
                background-color: #2563eb;
                border: 1px solid #2563eb;
            }
        
            /* ===== Varian Danger (opsional, tombol hapus/batal) ===== */
            QPushButton[class="danger"] {
                background-color: #7f1d1d;
                color: #fecaca;
                border: 1px solid #991b1b;
            }
            QPushButton[class="danger"]:hover {
                background-color: #991b1b;
                border: 1px solid #b91c1c;
            }
            QPushButton[class="danger"]:pressed {
                background-color: #6b1717;
                border: 1px solid #7f1d1d;
            }
        """)
        # self.cancel_btn.setObjectName("dangerBtn")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_download)
        btn_row.addWidget(self.cancel_btn)
        pl.addWidget(btn_frm)
        root.addWidget(progress_frame)
        # root.addStretch()

        foot_frame = QFrame()
        foot_layout = QVBoxLayout(foot_frame)

        ft_line1_frame = QFrame()
        ft_line1_frame.setContentsMargins(0,0,0,0)
        ft_line1_layout = QHBoxLayout(ft_line1_frame)
        ft_line1_layout.addWidget(self._label("Log"))
        self.clear_btn = QPushButton()
        self.clear_btn.setIcon(QIcon("assets/clear_log.svg"))
        self.clear_btn.setMaximumSize(QSize(40, 40))
        self.clear_btn.clicked.connect(lambda: self.log_output.clear())
        ft_line1_layout.addWidget(self.clear_btn)
        self.log_output = LogWidget()
        self.log_output.setStyleSheet("background-color: black; color: lightgreen; border-radius: 10px;")
        self.log_output.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.log_output.setMaximumHeight(500)

        foot_layout.addWidget(ft_line1_frame)
        foot_layout.addWidget(self.log_output)

        root.addWidget(foot_frame)

    @staticmethod
    def _label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("fieldLabel")
        return lbl

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select target folder", self.output_dir
        )
        if folder:
            self.output_dir = folder
            self.folder_input.setText(folder)

    def log(self, message: str):
        self.log_output.append_log(message)

    def _set_busy(self, busy: bool, status=None):
        self.download_btn.setEnabled(not busy)
        self.cancel_btn.setEnabled(busy)
        if status:
            self.status_label.setText(status)

    def on_most_played_toggled(self, checked: bool):
        if not checked:
            return

        if self.has_active_worker():
            self.most_played_cb.blockSignals(True)
            self.most_played_cb.setChecked(False)
            self.most_played_cb.blockSignals(False)
            return

        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "You must enter URL.")
            self.most_played_cb.setChecked(False)
            return

        self.progress_bar.setValue(0)
        self.detail_label.setText("Heatmap checking...")
        self.status_label.setText("Heatmap URL checking...")
        self.download_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.log("=" * 60)
        self.log(f"Heatmap checking: {url}")

        self.heatmap_worker = HeatmapCheckWorker(
            url=url,
            cookies_from_browser=self.cookies_combo.currentData(),
        )
        self.heatmap_worker.log_message.connect(self.log)
        self.heatmap_worker.result_ready.connect(self.on_heatmap_checked)
        self.heatmap_worker.start()

    def on_heatmap_checked(self, has_heatmap: bool, segment: dict, error: str):
        self.heatmap_worker = None
        self.download_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.detail_label.setText("Speed: -   |   ETA: -")

        if error:
            self.status_label.setText("Checking canceled" if "canceled" in error.lower() else "Heatmap failed")
            if "canceled" not in error.lower():
                QMessageBox.warning(self, "Invalid URL", error)
            self.most_played_cb.setChecked(False)
            return

        if not has_heatmap:
            self.status_label.setText("Can't found heatmap")
            QMessageBox.information(
                self,
                "Can't found heatmap",
                "Given URL didn't contain heatmap data, please change the url!",
                QMessageBox.Ok,
            )
            self.most_played_cb.setChecked(False)
            return

        start_seg = float(segment["start"])
        end_seg = float(segment["end"])
        message = (
            "Are you want to download most played segment at"
            f"{start_seg:.0f}-{end_seg:.0f}?"
        )
        reply = QMessageBox.question(
            self,
            "Confirm Most Played Segment",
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
        self.status_label.setText("Downloading...")
        self.detail_label.setText("Speed: -   |   ETA: -")
        self._set_busy(True)
        self.log("=" * 60)
        self.log(
            f"Most Played: {segment['start']:.0f}s–{segment['end']:.0f}s"
        )
        self.log(f"Folder: {self.output_dir}")
        self.log(f"Preset output: {preset}")
        self.log(f"Cookie browser: {browser or 'none'}")

        self.worker = MostPlayedDownloadWorker(
            url=self.url_input.text().strip(),
            output_dir=self.output_dir,
            segment=segment,
            compression_preset=preset,
            cookies_from_browser=browser,
        )
        self.worker.progress_changed.connect(self.on_progress)
        self.worker.log_message.connect(self.log)
        self.worker.finished_signal.connect(self.on_finished)
        self.worker.start()

    def start_download(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "URL is mandatory.")
            return

        if self.has_active_worker():
            return

        # Checkbox menjalankan pemeriksaan otomatis saat dicentang.
        if self.most_played_cb.isChecked():
            return

        browser = self.cookies_combo.currentData()
        self.progress_bar.setValue(0)
        self.status_label.setText("Downloading...")
        self.detail_label.setText("Speed: -   |   ETA: -")
        self.download_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.log("=" * 60)
        self.log(f"Downloading: {url}")
        self.log(f"Folder: {self.output_dir}")
        self.log(f"Preset output: {self.compression_combo.currentData()}")
        self.log(f"Cookie browser: {browser or 'none'}")

        self.worker = DownloadWorker(
            url=url,
            output_dir=self.output_dir,
            noplaylist=self.noplaylist_cb.isChecked(),
            compression_preset=self.compression_combo.currentData(),
            cookies_from_browser=browser,
        )

        self.worker.progress_changed.connect(self.on_progress)
        self.worker.log_message.connect(self.log)
        self.worker.finished_signal.connect(self.on_finished)
        self.worker.start()

    def cancel_download(self):
        if self.heatmap_worker and self.heatmap_worker.isRunning():
            self.heatmap_worker.cancel()
            self.status_label.setText("Heatmap canceled...")
            self.log("Heatmap cancel request sent.")
            self.cancel_btn.setEnabled(False)
            return

        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.status_label.setText("Cancellation...")
            self.log("Cancellation request sent.")
            self.cancel_btn.setEnabled(False)

    def on_progress(self, percent: float, speed: str, eta: str, status: str):
        self.progress_bar.setValue(max(0, min(100, int(percent))))
        self.status_label.setText(status)
        self.detail_label.setText(f"Speed: {speed}   |   ETA: {eta}")

    def on_finished(self, success: bool, filepath: str, info: dict):
        self.download_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)

        if success:
            self.progress_bar.setValue(100)
            self.status_label.setText("Done ✓")
            self.log("-" * 60)
            self.log(f"Title  : {info.get('title', '-')}")
            self.log(f"Origin  : {info.get('extractor_key', '-')}")
            if info.get("filepath"):
                self.log(f"File   : {info['filepath']}")
            self.log(f"Folder : {os.path.abspath(self.output_dir)}")
            self.log("-" * 60)
        else:
            self.status_label.setText("Failed / canceled")

        self.worker = None
        if self.most_played_cb.isChecked():
            self.most_played_cb.setChecked(False)

    def has_active_worker(self) -> bool:
        return (
            (self.worker is not None and self.worker.isRunning())
            or (
                self.heatmap_worker is not None
                and self.heatmap_worker.isRunning()
            )
        )

    def request_cancel(self):
        if self.heatmap_worker and self.heatmap_worker.isRunning():
            self.heatmap_worker.cancel()
            self.heatmap_worker.wait(2000)
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(2000)
