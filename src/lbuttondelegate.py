# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6.QtCore import Qt, QModelIndex, QRect, QEvent, QSize, Signal
from PySide6.QtWidgets import QStyledItemDelegate, QStyle, QApplication, QStyleOptionButton, QTableView
from PySide6.QtGui import QIcon, QPixmap, QColor


class LButtonDelegate(QStyledItemDelegate):
    buttonClicked = Signal(str)

    def __init__(self, icon_size: QSize = QSize(16, 16), parent=None):
        super().__init__(parent)
        self._icon_size = icon_size
        self._pressed_index: QModelIndex | None = None
        self._hovered_index: QModelIndex | None = None

    def setHoveredIndex(self, index: QModelIndex | None) -> None:
        if index == self._hovered_index:
            return
        old = self._hovered_index
        self._hovered_index = index
        view = self.parent()
        if view is not None:
            if old is not None and old.isValid():
                view.update(old)
            if index is not None and index.isValid():
                view.update(index)

    @staticmethod
    def _to_icon(value) -> QIcon | None:
        if value is None:
            return None
        if isinstance(value, QIcon):
            return value
        if isinstance(value, QPixmap):
            return QIcon(value)
        if isinstance(value, QColor):
            pixmap = QPixmap(16, 16)
            pixmap.fill(value)
            return QIcon(pixmap)
        return None

    def paint(self, painter, option, index: QModelIndex) -> None:
        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        icon = self._to_icon(index.data(Qt.ItemDataRole.DecorationRole))
        is_hovered = index == self._hovered_index
        rect = self._button_rect(option)

        painter.save()

        if is_hovered:
            button_opt = QStyleOptionButton()
            button_opt.rect = rect
            button_opt.state = QStyle.StateFlag.State_Enabled | QStyle.StateFlag.State_MouseOver
            button_opt.state |= (
                QStyle.StateFlag.State_Sunken
                if self._pressed_index == index
                else QStyle.StateFlag.State_Raised
            )
            style = QApplication.style()
            style.drawControl(QStyle.ControlElement.CE_PushButtonBevel, button_opt, painter)

        content_x = rect.x() + 4
        if is_hovered and icon is not None:
            icon_rect = QRect(
                content_x,
                rect.y() + (rect.height() - self._icon_size.height()) // 2,
                self._icon_size.width(),
                self._icon_size.height(),
            )
            icon.paint(painter, icon_rect, Qt.AlignmentFlag.AlignCenter)
            content_x = icon_rect.right() + 6

        if text:
            text_rect = QRect(content_x, rect.y(), rect.right() - content_x, rect.height())
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                text,
            )

        painter.restore()

    def editorEvent(self, event, model, option, index: QModelIndex) -> bool:
        if event.type() == QEvent.Type.MouseButtonPress:
            pos = event.position().toPoint()
            if self._button_rect(option).contains(pos):
                self._pressed_index = index
                self.parent().update(index)
                return True

        elif event.type() == QEvent.Type.MouseButtonRelease:
            pos = event.position().toPoint()
            if self._pressed_index == index and self._button_rect(option).contains(pos):
                text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
                self.buttonClicked.emit(text)
            self._pressed_index = None
            self.parent().update(index)
            return True

        return super().editorEvent(event, model, option, index)

    def _button_rect(self, option) -> QRect:
        margin = 4
        return option.rect.adjusted(margin, margin, -margin, -margin)


class HoverTrackingTableView(QTableView):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)

    def mouseMoveEvent(self, event) -> None:
        index = self.indexAt(event.position().toPoint())
        self._update_hover(index if index.isValid() else None)
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:
        self._update_hover(None)
        super().leaveEvent(event)

    def _update_hover(self, index: QModelIndex | None) -> None:
        for column in range(self.model().columnCount() if self.model() else 0):
            delegate = self.itemDelegateForColumn(column)
            if isinstance(delegate, LButtonDelegate):
                if index is not None and index.column() == column:
                    delegate.setHoveredIndex(index)
                else:
                    delegate.setHoveredIndex(None)
