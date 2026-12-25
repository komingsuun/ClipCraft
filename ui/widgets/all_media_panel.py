import os
import subprocess
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    Qt, QSortFilterProxyModel, QTimer, QUrl, QSize, QEvent, QRect,
)
from PySide6.QtGui import QDesktopServices, QPainter, QPixmap, QImage, QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QPushButton, QListView, QStyledItemDelegate, QStyle, QMenu,
    QMessageBox, QSizePolicy,
)

from core.config import load_config
from .media_scanner import MediaScanner
from .media_list_model import MediaListModel
from .thumbnail_loader import ThumbnailLoader


class _MediaFilterProxy(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.kind_filter = "All"
        self.sort_mode = "Newest"
        self.setDynamicSortFilter(True)

    def filterAcceptsRow(self, source_row, source_parent):
        model = self.sourceModel()
        index = model.index(source_row, 0, source_parent)
        kind = model.data(index, MediaListModel.KindRole)
        if self.kind_filter != "All" and kind != self.kind_filter.lower():
            return False
        pattern = self.filterRegularExpression()
        if pattern.pattern():
            name = str(model.data(index, Qt.ItemDataRole.DisplayRole) or "")
            path = str(model.data(index, MediaListModel.PathRole) or "")
            if not pattern.match(name).hasMatch() and not pattern.match(path).hasMatch():
                return False
        return True

    def lessThan(self, left, right):
        model = self.sourceModel()
        if self.sort_mode == "Name":
            a = str(model.data(left, Qt.ItemDataRole.DisplayRole) or "").casefold()
            b = str(model.data(right, Qt.ItemDataRole.DisplayRole) or "").casefold()
            return a < b
        return float(model.data(left, MediaListModel.ModifiedRole) or 0) < float(
            model.data(right, MediaListModel.ModifiedRole) or 0
        )

class _MediaDelegate(QStyledItemDelegate):
    THUMB_SIZE = QSize(112, 68)

    def paint(self, painter, option, index):
        painter.save()
        rect = option.rect
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)

        # --- Ambil semua data dulu di awal ---
        name = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        size = int(index.data(MediaListModel.SizeRole) or 0)
        modified = float(index.data(MediaListModel.ModifiedRole) or 0)
        duration = int(index.data(MediaListModel.DurationRole) or 0)
        mime = str(index.data(MediaListModel.MimeRole) or "")
        kind = str(index.data(MediaListModel.KindRole) or "").capitalize()

        try:
            # date_text = datetime.fromtimestamp(modified).strftime("%Y-%m-%d")
            date_text = datetime.fromtimestamp(modified).strftime("%Y-%m-%d %H:%M:%S")
        except (ValueError, OSError, OverflowError):
            date_text = ""

        size_text = self._format_size(size)
        duration_text = self._format_duration(duration) if duration else ""
        mime_short = mime.split("/")[-1] if mime else ""

        # --- Background ---
        if selected:
            painter.fillRect(rect, option.palette.highlight())
        elif hovered:
            base = option.palette.base().color()
            hover_color = base.lighter(115) if base.lightness() < 128 else base.darker(110)
            painter.fillRect(rect, hover_color)

        # --- Thumbnail ---
        thumb_rect = rect.adjusted(9, 8, -rect.width() + (9 + self.THUMB_SIZE.width() + 4), -8)
        thumb_rect.setSize(self.THUMB_SIZE)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(option.palette.mid())
        painter.drawRoundedRect(thumb_rect, 5, 5)

        image = index.data(MediaListModel.ThumbnailRole)
        if isinstance(image, QImage) and not image.isNull():
            pixmap = QPixmap.fromImage(image).scaled(
                thumb_rect.size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            target = pixmap.rect()
            target.moveCenter(thumb_rect.center())
            painter.drawPixmap(target, pixmap)

            # Badge durasi (duration sudah tersedia)
            if duration:
                fm_dur = painter.fontMetrics()
                tw = fm_dur.horizontalAdvance(duration_text)
                th = fm_dur.height()
                pad_x, pad_y = 4, 2
                badge_w = tw + pad_x * 2
                badge_h = th + pad_y * 2
                badge_rect = QRect(
                    thumb_rect.right() - badge_w - 3,
                    thumb_rect.bottom() - badge_h - 3,
                    badge_w, badge_h,
                )
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(0, 0, 0, 160))
                painter.drawRoundedRect(badge_rect, 3, 3)
                painter.setPen(QColor("#ffffff"))
                painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, duration_text)
        else:
            kind = index.data(MediaListModel.KindRole) or "media"
            painter.setPen(option.palette.text().color())
            painter.drawText(thumb_rect, Qt.AlignmentFlag.AlignCenter,
                             "VIDEO" if kind == "video" else "IMAGE")

        # --- Teks ---
        text_x = thumb_rect.right() + 11
        fm = painter.fontMetrics()
        text_width = max(20, rect.right() - text_x - 10)

        if selected:
            name_color = option.palette.highlightedText().color()
            info_color = name_color
        else:
            base_color = option.palette.text().color()
            name_color = base_color
            info_color = base_color.darker(140) if base_color.lightness() > 128 else base_color.lighter(140)

        line_h = fm.height()

        painter.setPen(name_color)
        name_rect = rect.adjusted(text_x - rect.left(), 4, -10, -(rect.height() - 4 - line_h))
        painter.drawText(name_rect,
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         fm.elidedText(name, Qt.TextElideMode.ElideRight, text_width))

        painter.setPen(info_color)
        # line1 = "  •  ".join(p for p in (size_text, mime_short) if p)
        line1 = "  •  ".join(
            p for p in (kind, size_text, mime_short) if p
        )
        line1_rect = rect.adjusted(text_x - rect.left(), 4 + line_h, -10,
                                   -(rect.height() - 4 - 2 * line_h))
        painter.drawText(line1_rect,
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         fm.elidedText(line1, Qt.TextElideMode.ElideRight, text_width))

        line2_rect = rect.adjusted(text_x - rect.left(), 4 + 2 * line_h, -10, -4)
        painter.drawText(line2_rect,
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         fm.elidedText(date_text, Qt.TextElideMode.ElideRight, text_width))

        painter.restore()

    @staticmethod
    def _format_size(size):
        value = float(size)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if value < 1024 or unit == "TB":
                return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
            value /= 1024

    @staticmethod
    def _format_duration(seconds):
        seconds = int(seconds)
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

    def sizeHint(self, option, index):
        return QSize(260, 88)

class AllMediaPanel(QWidget):
    """Flat, searchable media collection with asynchronous scanning/thumbnails."""

    def __init__(self, on_open_media, parent=None):
        super().__init__(parent)
        self.on_open_media = on_open_media
        self.setObjectName("allMediaPanel")
        self.setMinimumWidth(400)
        self.setMaximumWidth(480)

        self.model = MediaListModel(self)
        self.proxy = _MediaFilterProxy(self)
        self.proxy.setSourceModel(self.model)
        self.proxy.setSortRole(MediaListModel.ModifiedRole)
        self.proxy.sort(0, Qt.SortOrder.DescendingOrder)
        self.thumbnails = ThumbnailLoader(self)
        self.thumbnails.thumbnail_ready.connect(self._thumbnail_ready)
        self.scanner = None

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(4)

        header = QHBoxLayout()
        title = QLabel("All Media")
        title.setObjectName("allMediaTitle")
        self.count_label = QLabel("0 items")
        self.count_label.setObjectName("detailLabel")
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(self.count_label)
        root.addLayout(header)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search media...")
        self.search_edit.textChanged.connect(self._apply_search)
        root.addWidget(self.search_edit)

        controls = QHBoxLayout()
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["All", "Video", "Image"])
        self.filter_combo.currentTextChanged.connect(self._apply_filter)
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["Newest", "Oldest", "Name"])
        self.sort_combo.currentTextChanged.connect(self._apply_sort)
        controls.addWidget(self.filter_combo, 1)
        controls.addWidget(self.sort_combo, 1)
        root.addLayout(controls)

        self.view = QListView()
        self.view.setObjectName("allMediaList")
        self.view.setModel(self.proxy)
        self.view.setItemDelegate(_MediaDelegate(self.view))
        self.view.setUniformItemSizes(True)
        self.view.setSelectionMode(QListView.SelectionMode.SingleSelection)
        self.view.setEditTriggers(QListView.EditTrigger.NoEditTriggers)
        self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.view.doubleClicked.connect(self._open_index)
        self.view.customContextMenuRequested.connect(self._show_context_menu)
        self.view.verticalScrollBar().valueChanged.connect(self._schedule_visible_thumbnails)
        self.view.viewport().installEventFilter(self)
        root.addWidget(self.view, 1)

        self.view.setMouseTracking(True)
        self.view.viewport().setMouseTracking(True)
        self.view.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        footer = QHBoxLayout()
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("detailLabel")
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh)
        footer.addWidget(self.status_label, 1)
        footer.addWidget(self.refresh_button)
        root.addLayout(footer)

        self.refresh_timer = QTimer(self)
        self.refresh_timer.setSingleShot(True)
        self.refresh_timer.timeout.connect(self._load_visible_thumbnails)
        self.refresh()

    def _media_root(self):
        config = load_config()
        configured = config.get("paths", {}).get("download_dir", "downloads")
        root = Path(configured).expanduser()
        if not root.is_absolute():
            root = Path.cwd() / root
        return root.resolve()

    def refresh(self):
        if self.scanner and self.scanner.isRunning():
            self.scanner.requestInterruption()
            self.scanner.wait(1200)
        root = self._media_root()
        excluded = [root / "tmp"]
        self.status_label.setText("Scanning...")
        self.refresh_button.setEnabled(False)
        self.scanner = MediaScanner(str(root), excluded, self)
        self.scanner.results_ready.connect(self._scan_finished)
        self.scanner.scan_error.connect(self._scan_failed)
        self.scanner.start()

    def _scan_finished(self, items):
        self.model.set_items(items)
        self._apply_search(self.search_edit.text())
        self._apply_filter(self.filter_combo.currentText())
        self._apply_sort(self.sort_combo.currentText())
        self.count_label.setText(f"{len(items):,} items")
        self.status_label.setText("Scan complete")
        self.refresh_button.setEnabled(True)
        self._schedule_visible_thumbnails()

    def _scan_failed(self, message):
        self.status_label.setText("Scan failed")
        self.refresh_button.setEnabled(True)
        QMessageBox.warning(self, "All Media", f"Unable to scan media files:\n{message}")

    def _apply_search(self, text):
        from PySide6.QtCore import QRegularExpression
        self.proxy.setFilterRegularExpression(
            QRegularExpression(QRegularExpression.escape(text),
                              QRegularExpression.PatternOption.CaseInsensitiveOption)
        )
        self._schedule_visible_thumbnails()

    def _apply_filter(self, value):
        self.proxy.kind_filter = value
        self.proxy.invalidateFilter()
        self._schedule_visible_thumbnails()

    def _apply_sort(self, value):
        self.proxy.sort_mode = value
        order = (
            Qt.SortOrder.DescendingOrder
            if value == "Newest"
            else Qt.SortOrder.AscendingOrder
        )
        self.proxy.sort(0, order)
        self._schedule_visible_thumbnails()

    def _schedule_visible_thumbnails(self, *_):
        self.refresh_timer.start(100)

    def eventFilter(self, watched, event):
        if watched is self.view.viewport() and event.type() in (
            QEvent.Type.Resize, QEvent.Type.Show,
        ):
            self._schedule_visible_thumbnails()
        return super().eventFilter(watched, event)

    def _load_visible_thumbnails(self):
        if self.proxy.rowCount() == 0:
            return
        top = self.view.indexAt(self.view.viewport().rect().topLeft())
        bottom = self.view.indexAt(self.view.viewport().rect().bottomLeft())
        first = top.row() if top.isValid() else 0
        last = bottom.row() if bottom.isValid() else min(self.proxy.rowCount() - 1, first + 15)
        first = max(0, first - 4)
        last = min(self.proxy.rowCount() - 1, last + 4)

        for proxy_row in range(first, last + 1):
            proxy_index = self.proxy.index(proxy_row, 0)
            source_index = self.proxy.mapToSource(proxy_index)
            path = self.model.data(source_index, MediaListModel.PathRole)
            if self.model.data(source_index, MediaListModel.ThumbnailRole) is not None:
                continue
            self.thumbnails.request(
                path,
                _MediaDelegate.THUMB_SIZE.width(),
                _MediaDelegate.THUMB_SIZE.height(),
            )

    def _thumbnail_ready(self, path, image):
        self.model.set_thumbnail(path, image)

    def _selected_path(self, pos=None):
        index = self.view.indexAt(pos) if pos is not None else self.view.currentIndex()
        if not index.isValid():
            return None
        source = self.proxy.mapToSource(index)
        return self.model.data(source, MediaListModel.PathRole)

    def _open_index(self, index):
        if not index.isValid():
            return
        path = self.proxy.mapToSource(index).data(MediaListModel.PathRole)
        self.on_open_media(path)

    def _show_context_menu(self, pos):
        path = self._selected_path(pos)
        if not path:
            return
        menu = QMenu(self)
        open_action = menu.addAction("Open")
        location_action = menu.addAction("Open File Location")
        copy_action = menu.addAction("Copy Path")
        menu.addSeparator()
        delete_action = menu.addAction("Delete")
        chosen = menu.exec(self.view.viewport().mapToGlobal(pos))

        if chosen is open_action:
            self.on_open_media(path)
        elif chosen is location_action:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(path)))
        elif chosen is copy_action:
            from PySide6.QtWidgets import QApplication
            QApplication.clipboard().setText(path)
        elif chosen is delete_action:
            self._delete_media(path)

    def _delete_media(self, path):
        answer = QMessageBox.question(
            self, "Delete Media", f"Permanently delete this file?\n\n{path}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            os.remove(path)
            self.model.remove_path(path)
            self.count_label.setText(f"{self.model.rowCount():,} items")
            self.status_label.setText("File deleted")
        except OSError as exc:
            QMessageBox.warning(self, "Delete Media", f"Could not delete file:\n{exc}")

    def shutdown(self):
        if self.scanner and self.scanner.isRunning():
            self.scanner.requestInterruption()
            self.scanner.wait(1500)
        self.thumbnails.wait_for_done(1500)
