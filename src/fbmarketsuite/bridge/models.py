"""Secret-safe QAbstractListModels exposed to QML."""

from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QAbstractListModel, QModelIndex, Qt, QByteArray, Slot


class DictListModel(QAbstractListModel):
    def __init__(self, roles: tuple[str, ...], loader: Callable[[], list[dict[str, Any]]], parent=None):
        super().__init__(parent)
        self._role_names = roles
        self._roles = {Qt.UserRole + index + 1: name for index, name in enumerate(roles)}
        self._loader = loader
        self._items: list[dict[str, Any]] = []
        self.refresh()

    def roleNames(self):
        return {role: QByteArray(name.encode("utf-8")) for role, name in self._roles.items()}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._items)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._items):
            return None
        name = self._roles.get(role)
        return self._items[index.row()].get(name) if name else None

    @Slot()
    def refresh(self):
        items = list(self._loader())
        self.beginResetModel()
        self._items = items
        self.endResetModel()

    def item(self, row: int) -> dict[str, Any] | None:
        return dict(self._items[row]) if 0 <= row < len(self._items) else None

    def items(self) -> list[dict[str, Any]]:
        return [dict(item) for item in self._items]
