
import sys
import os

from PySide6.QtCore import Qt, QPoint, QTimer, QEvent, QSize, QUrl
from PySide6.QtGui import QGuiApplication, QIcon, QDesktopServices
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QStackedWidget, QVBoxLayout, QWidget,
    QSizeGrip, QFrame, QSizePolicy, QToolButton, QButtonGroup,
)

from _version import get_version
from core.common import STYLESHEET
from core.config import load_config
from ui.pages.compression_page import CompressionPage
from ui.pages.cutter_page import CutterPage
from ui.pages.downloader_page import DownloaderPage
from ui.pages.settings_page import SettingsPage
from ui.widgets.custom_title_bar import CustomTitleBar
from ui.widgets.all_media_panel import AllMediaPanel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("ClipCraft")
        self.resize(960, 700)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setStyleSheet(STYLESHEET)

        # ==== Main Frame ====
        self.main_frame = QFrame()
        self.main_frame.setObjectName("rootFrame")
        self.main_frame.setAttribute(
            Qt.WidgetAttribute.WA_StyledBackground, True
        )
        self.setCentralWidget(self.main_frame)

        main_layout = QVBoxLayout(self.main_frame)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ==== Root Frame ====
        self.root_frame = QFrame()
        self.root_frame.setObjectName("rootFrame")
        main_layout.addWidget(self.root_frame)

        root_layout = QVBoxLayout(self.root_frame)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ==== Custom Title Bar ====
        self.title_bar = CustomTitleBar(self, "ClipCraft")
        root_layout.addWidget(self.title_bar)

        # ==== Body ====
        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(5, 0, 0, 5)
        body_layout.setSpacing(0)
        root_layout.addWidget(body, stretch=1)

        # ==== Main Sidebar ====
        self.sidebar = QWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(90)

        side_layout = QVBoxLayout(self.sidebar)
        side_layout.setContentsMargins(5, 16, 5, 16)
        side_layout.setSpacing(8)

        # ==== All Media Button (Independent) ====
        self.btn_all_media = self._nav_button(
            "All Media", "video-x-generic"
        )
        self.btn_all_media.setIcon(
            QIcon("./assets/png/all_media.png")
        )
        self.btn_all_media.setIconSize(QSize(20, 20))
        self.btn_all_media.setCheckable(True)
        self.btn_all_media.clicked.connect(self._toggle_all_media)

        # ==== Navigation Buttons ====
        self.btn_cutter = self._nav_button("Cutter", "cutter")
        self.btn_cutter.setIcon(QIcon("./assets/png/scissors.png"))
        self.btn_cutter.setIconSize(QSize(20, 20))

        self.btn_downloader = self._nav_button("Grabber", "download")
        self.btn_downloader.setIcon(QIcon("./assets/png/download.png"))
        self.btn_downloader.setIconSize(QSize(20, 20))

        self.btn_compression = self._nav_button(
            "Zipper", "file-video"
        )
        self.btn_compression.setIcon(QIcon("./assets/png/compress-alt.png"))
        self.btn_compression.setIconSize(QSize(20, 20))


        self.btn_settings = self._nav_button("Settings", "settings")
        self.btn_settings.setIcon(QIcon("./assets/png/settings.png"))
        self.btn_settings.setIconSize(QSize(20, 20))

        # Exclusive group for main navigation only
        self.side_bar_grp = QButtonGroup(self)
        self.side_bar_grp.setExclusive(True)

        for btn in (
            self.btn_cutter,
            self.btn_downloader,
            self.btn_compression,
            self.btn_settings,
        ):
            self.side_bar_grp.addButton(btn)

        # Sidebar layout
        side_layout.addWidget(self.btn_all_media)

        for btn in self.side_bar_grp.buttons():
            side_layout.addWidget(btn)

        side_layout.addStretch()

        version_label = QLabel(f"{get_version()}")
        version_label.setObjectName("detailLabel")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side_layout.addWidget(version_label)

        body_layout.addWidget(self.sidebar)

        # ==== All Media Side Panel ====
        self.all_media_panel = AllMediaPanel(self._open_media, body)
        self.all_media_panel.setVisible(False)
        body_layout.addWidget(self.all_media_panel)

        # ==== Pages ====
        self.pages = QStackedWidget()

        self.page_cutter = CutterPage()
        self.page_downloader = DownloaderPage()
        self.page_compression = CompressionPage()
        self.page_settings = SettingsPage()

        self.page_cutter.navigate_to_menu.connect(self._navigate_menu)

        for page in (
            self.page_cutter,
            self.page_downloader,
            self.page_compression,
            self.page_settings,
        ):
            self.pages.addWidget(page)

        body_layout.addWidget(self.pages, stretch=1)

        # ==== Resize Grip ====
        self.size_grip = QSizeGrip(self.root_frame)

        # ==== Navigation ====
        self.btn_cutter.clicked.connect(
            lambda: self._go(0, self.btn_cutter)
        )
        self.btn_downloader.clicked.connect(
            lambda: self._go(1, self.btn_downloader)
        )
        self.btn_compression.clicked.connect(
            lambda: self._go(2, self.btn_compression)
        )
        self.btn_settings.clicked.connect(
            lambda: self._go(3, self.btn_settings)
        )

        # Initial page
        self._go(0, self.btn_cutter)

        self.update_window_style()

    @staticmethod
    def _nav_button(text: str, icon_name: str) -> QToolButton:
        btn = QToolButton()
        btn.setObjectName("navBtn")
        btn.setText(text)
        btn.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextUnderIcon
        )
        btn.setIconSize(QSize(20, 20))
        btn.setCheckable(True)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        btn.setMinimumHeight(75)
        btn.setIcon(QIcon.fromTheme(icon_name))
        return btn

    # ==== All Media ====
    def _toggle_all_media(self, checked: bool):
        self.all_media_panel.setVisible(checked)

        if checked:
            self.all_media_panel.search_edit.setFocus()

    def _open_media(self, path: str):
        extension = os.path.splitext(path)[1].lower()

        image_extensions = {
            ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif",
            ".tif", ".tiff", ".avif", ".heic",
        }

        if extension in image_extensions:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))
            return

        try:
            self.page_cutter.load_video(path)
        except Exception as exc:
            QMessageBox.warning(
                self,
                "Open Media",
                f"Unable to load video:\n{exc}",
            )
            return

        # Switch to Cutter without closing All Media
        self._go(0, self.btn_cutter)

    # ==== Navigation ====
    def _go(self, index: int, btn=None):
        if index == 0:
            self.page_cutter.refresh_settings()

        if btn is not None:
            btn.setChecked(True)

        self.pages.setCurrentIndex(index)

    def _navigate_menu(self):
        self._go(2, self.btn_compression)

    # ==== Window Events ====
    def changeEvent(self, event):
        super().changeEvent(event)

        if event.type() == QEvent.Type.WindowStateChange:
            self.update_window_style()

    def update_window_style(self):
        radius = 0 if self.isMaximized() else 12

        self.setStyleSheet(STYLESHEET + f"""
            QFrame#rootFrame {{
                background-color: #1e293b;
                border: 1px solid transparent;
                border-radius: {radius}px;
            }}
        """)

    def _center_on_screen(self):
        screen = (
            QGuiApplication.screenAt(self.pos())
            or QGuiApplication.primaryScreen()
        )

        if screen is None:
            return

        geo = screen.availableGeometry()
        frame = self.frameGeometry()
        frame.moveCenter(geo.center())
        self.move(frame.topLeft())

    def showEvent(self, event):
        super().showEvent(event)

        if not getattr(self, "_centered", False):
            self._centered = True
            QTimer.singleShot(0, self._center_on_screen)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if hasattr(self, "size_grip"):
            QTimer.singleShot(0, self._position_size_grip)

    def _position_size_grip(self):
        if not hasattr(self, "size_grip"):
            return

        self.size_grip.adjustSize()

        self.size_grip.move(
            self.root_frame.rect().bottomRight()
            - QPoint(
                self.size_grip.width(),
                self.size_grip.height(),
            )
            + QPoint(1, 1)
        )

        self.size_grip.raise_()

    # ==== Application Exit ====
    def closeEvent(self, event):
        active = []

        if self.page_downloader.has_active_worker():
            active.append("Downloader")

        if self.page_compression.has_active_worker():
            active.append("Video Compression")

        if self.page_cutter.has_active_worker():
            active.append("Video Cutter")

        if active and load_config()["ui"]["confirm_on_exit"]:
            reply = QMessageBox.question(
                self,
                "Confirmation",
                f"Process still running ({', '.join(active)}). "
                "Cancel and quit?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
            )

            if reply == QMessageBox.StandardButton.Yes:
                self.page_downloader.request_cancel()
                self.page_compression.request_cancel()
                self.page_cutter.request_cancel()
                self.all_media_panel.shutdown()
                event.accept()
            else:
                event.ignore()

        else:
            if active:
                self.page_downloader.request_cancel()
                self.page_compression.request_cancel()
                self.page_cutter.request_cancel()

            self.all_media_panel.shutdown()
            event.accept()
