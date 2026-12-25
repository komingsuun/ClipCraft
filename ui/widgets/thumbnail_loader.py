import hashlib
import os
import subprocess
from pathlib import Path

from PySide6.QtCore import (
    QObject, QRunnable, QThreadPool, Signal, Slot, QStandardPaths, Qt,
)
from PySide6.QtGui import QImage, QImageReader


class _Signals(QObject):
    loaded = Signal(str, QImage)


class _ThumbnailTask(QRunnable):
    def __init__(self, path, cache_dir, width, height, ffmpeg):
        super().__init__()
        self.path = path
        self.cache_dir = cache_dir
        self.width = width
        self.height = height
        self.ffmpeg = ffmpeg
        self.signals = _Signals()

    @Slot()
    def run(self):
        image = QImage()
        try:
            os.makedirs(self.cache_dir, exist_ok=True)
            try:
                stat = os.stat(self.path)
                token = f"{self.path}|{stat.st_size}|{stat.st_mtime_ns}|{self.width}x{self.height}"
            except OSError:
                token = f"{self.path}|{self.width}x{self.height}"
            key = hashlib.sha1(token.encode("utf-8", "ignore")).hexdigest()
            cache_path = os.path.join(self.cache_dir, key + ".jpg")

            if os.path.isfile(cache_path):
                image = QImage(cache_path)
            elif Path(self.path).suffix.lower() in {
                ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif",
                ".tiff", ".avif", ".heic",
            }:
                reader = QImageReader(self.path)
                reader.setAutoTransform(True)
                image = reader.read()
                if not image.isNull():
                    image = image.scaled(
                        self.width,
                        self.height,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                    image.save(cache_path, "JPG", 82)
            else:
                command = [
                    self.ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                    "-ss", "1", "-i", self.path, "-frames:v", "1",
                    "-vf", f"scale={self.width}:{self.height}:force_original_aspect_ratio=decrease",
                    "-q:v", "4", cache_path,
                ]
                subprocess.run(
                    command,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=18,
                    check=False,
                )
                if os.path.isfile(cache_path):
                    image = QImage(cache_path)
        except Exception:
            image = QImage()

        self.signals.loaded.emit(self.path, image)


class ThumbnailLoader(QObject):
    thumbnail_ready = Signal(str, QImage)

    def __init__(self, parent=None, max_threads=3):
        super().__init__(parent)
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(max_threads)
        base = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.CacheLocation
        )
        self.cache_dir = os.path.join(
            base or os.path.expanduser("~/.cache"), "ClipCraft", "thumbnails"
        )
        self.pending = set()
        self.ffmpeg = "ffmpeg"

    @Slot(str, QImage)
    def _relay_thumbnail(self, path, image):
        self.pending.discard(path)
        self.thumbnail_ready.emit(path, image)

    def request(self, path, width, height):
        if path in self.pending:
            return
        self.pending.add(path)
        task = _ThumbnailTask(path, self.cache_dir, width, height, self.ffmpeg)
        task.signals.loaded.connect(self._relay_thumbnail)
        self.pool.start(task)

    def wait_for_done(self, timeout_ms=2500):
        self.pool.waitForDone(timeout_ms)
