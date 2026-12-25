
import os
import mimetypes
import json
import subprocess

from pathlib import Path
from PySide6.QtCore import QThread, Signal


VIDEO_EXTENSIONS = {
    ".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".flv",
    ".wmv", ".mpg", ".mpeg", ".3gp", ".ts", ".mts", ".m2ts",
}

IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff",
    ".avif", ".heic",
}

MEDIA_EXTENSIONS = VIDEO_EXTENSIONS | IMAGE_EXTENSIONS


class MediaScanner(QThread):
    """Recursively scan media files without blocking the GUI thread."""

    results_ready = Signal(list)
    scan_error = Signal(str)

    def __init__(self, root_path: str, excluded_paths=None, parent=None):
        super().__init__(parent)
        self.root_path = Path(root_path).expanduser()
        self.excluded_paths = {
            os.path.normcase(os.path.abspath(str(path)))
            for path in (excluded_paths or [])
        }

    @staticmethod
    def _get_mime(path):
        mime, _ = mimetypes.guess_type(path)
        return mime or "application/octet-stream"

    @staticmethod
    def _get_duration(path):
        command = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "json",
            path,
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=10,
                check=True,
            )

            data = json.loads(result.stdout)
            return int(float(data["format"]["duration"]))

        except (
            subprocess.SubprocessError,
            OSError,
            ValueError,
            KeyError,
            TypeError,
            json.JSONDecodeError,
        ):
            return 0

    def run(self):
        items = []

        try:
            if not self.root_path.exists():
                self.results_ready.emit(items)
                return

            for current, dirs, files in os.walk(self.root_path):
                if self.isInterruptionRequested():
                    return

                dirs[:] = [
                    name for name in dirs
                    if os.path.normcase(
                        os.path.abspath(os.path.join(current, name))
                    ) not in self.excluded_paths
                ]

                for filename in files:
                    if self.isInterruptionRequested():
                        return

                    path = os.path.join(current, filename)
                    suffix = Path(filename).suffix.lower()

                    if suffix not in MEDIA_EXTENSIONS:
                        continue

                    try:
                        stat = os.stat(path)
                    except OSError:
                        continue

                    kind = (
                        "video"
                        if suffix in VIDEO_EXTENSIONS
                        else "image"
                    )

                    mime = self._get_mime(path)

                    duration = (
                        self._get_duration(path)
                        if kind == "video"
                        else 0
                    )

                    items.append({
                        "path": os.path.abspath(path),
                        "name": filename,
                        "kind": kind,
                        "size": stat.st_size,
                        "modified": stat.st_mtime,
                        "mime": mime,
                        "duration": duration,
                    })

            if not self.isInterruptionRequested():
                self.results_ready.emit(items)

        except Exception as exc:
            self.scan_error.emit(str(exc))

# import os
# from pathlib import Path
#
# from PySide6.QtCore import QThread, Signal
#
# VIDEO_EXTENSIONS = {
#     ".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".flv",
#     ".wmv", ".mpg", ".mpeg", ".3gp", ".ts", ".mts", ".m2ts",
# }
# IMAGE_EXTENSIONS = {
#     ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff",
#     ".avif", ".heic",
# }
# MEDIA_EXTENSIONS = VIDEO_EXTENSIONS | IMAGE_EXTENSIONS
#
#
# class MediaScanner(QThread):
#     """Recursively scan media files without blocking the GUI thread."""
#
#     results_ready = Signal(list)
#     scan_error = Signal(str)
#
#     def __init__(self, root_path: str, excluded_paths=None, parent=None):
#         super().__init__(parent)
#         self.root_path = Path(root_path).expanduser()
#         self.excluded_paths = {
#             os.path.normcase(os.path.abspath(str(path)))
#             for path in (excluded_paths or [])
#         }
#
#     def run(self):
#         items = []
#         try:
#             if not self.root_path.exists():
#                 self.results_ready.emit(items)
#                 return
#
#             for current, dirs, files in os.walk(self.root_path):
#                 if self.isInterruptionRequested():
#                     return
#
#                 current_abs = os.path.normcase(os.path.abspath(current))
#                 dirs[:] = [
#                     name for name in dirs
#                     if os.path.normcase(os.path.abspath(os.path.join(current, name)))
#                     not in self.excluded_paths
#                 ]
#
#                 for filename in files:
#                     if self.isInterruptionRequested():
#                         return
#                     path = os.path.join(current, filename)
#                     suffix = Path(filename).suffix.lower()
#                     if suffix not in MEDIA_EXTENSIONS:
#                         continue
#                     try:
#                         stat = os.stat(path)
#                     except OSError:
#                         continue
#
#                     kind = "video" if suffix in VIDEO_EXTENSIONS else "image"
#                     items.append({
#                         "path": os.path.abspath(path),
#                         "name": filename,
#                         "kind": kind,
#                         "size": stat.st_size,
#                         "modified": stat.st_mtime,
#                     })
#
#             if not self.isInterruptionRequested():
#                 self.results_ready.emit(items)
#         except Exception as exc:
#             self.scan_error.emit(str(exc))
