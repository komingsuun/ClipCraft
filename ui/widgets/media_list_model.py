from PySide6.QtCore import QAbstractListModel, QModelIndex, Qt


class MediaListModel(QAbstractListModel):
    PathRole = int(Qt.ItemDataRole.UserRole) + 1
    KindRole = PathRole + 1  # +2
    SizeRole = PathRole + 2  # +3
    ModifiedRole = PathRole + 3  # +4
    ThumbnailRole = PathRole + 4  # +5
    DurationRole = PathRole + 5  # +6
    MimeRole = PathRole + 6  # +7

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []
        self._thumbnails = {}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._items)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._items):
            return None
        item = self._items[index.row()]
        path = item["path"]

        if role == Qt.ItemDataRole.DisplayRole:
            return item["name"]
        if role == self.PathRole:
            return path
        if role == self.KindRole:
            return item["kind"]
        if role == self.SizeRole:
            return item["size"]
        if role == self.ModifiedRole:
            return item["modified"]
        if role == self.ThumbnailRole:
            return self._thumbnails.get(path)
        if role == self.DurationRole:
            return item.get("duration", 0)
        if role == self.MimeRole:
            return item.get("mime", "")
        return None

    def roleNames(self):
        roles = super().roleNames()
        roles.update({
            self.PathRole: b"path",
            self.KindRole: b"kind",
            self.SizeRole: b"size",
            self.ModifiedRole: b"modified",
            self.ThumbnailRole: b"thumbnail",
            self.DurationRole: b"duration",
            self.MimeRole: b"mime",
        })
        return roles

    def set_items(self, items):
        self.beginResetModel()
        self._items = list(items)
        valid_paths = {item["path"] for item in self._items}
        self._thumbnails = {
            path: image for path, image in self._thumbnails.items()
            if path in valid_paths
        }
        self.endResetModel()

    def item_at(self, row):
        return self._items[row] if 0 <= row < len(self._items) else None

    def all_items(self):
        return list(self._items)

    def set_thumbnail(self, path, image):
        if not image.isNull():
            self._thumbnails[path] = image
            for row, item in enumerate(self._items):
                if item["path"] == path:
                    idx = self.index(row, 0)
                    self.dataChanged.emit(idx, idx, [self.ThumbnailRole])
                    break

    def remove_path(self, path):
        for row, item in enumerate(self._items):
            if item["path"] == path:
                self.beginRemoveRows(QModelIndex(), row, row)
                self._items.pop(row)
                self._thumbnails.pop(path, None)
                self.endRemoveRows()
                return
