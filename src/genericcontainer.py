# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6.QtCore import Signal, QEvent, QObject
from PySide6.QtWidgets import QScrollArea, QWidget, QVBoxLayout, QSpacerItem, QSizePolicy


class GenericContainerWidget(QScrollArea):

    item_selected = Signal(str, QWidget)
    item_removed = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)

        self._widgets: dict[str, QWidget] = {}
        self._selected_id: str | None = None

    def _get_layout(self) -> QVBoxLayout:
        container = self.widget()
        if not container:
            container = QWidget(self)
            self.setWidget(container)

        layout = container.layout()
        if not layout:
            layout = QVBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(2)
            spacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
            layout.addItem(spacer)
        return layout

    def add_widget(self, item_id: str, widget: QWidget, select: bool = False):
        if item_id in self._widgets:
            return

        self._widgets[item_id] = widget
        layout = self._get_layout()

        spacer_index = max(0, layout.count() - 1)
        layout.insertWidget(spacer_index, widget)

        widget.installEventFilter(self)

        if select:
            self.set_selected(item_id)
        else:
            widget.setProperty("selected", False)

    def remove_widget(self, item_id: str):
        widget = self._widgets.pop(item_id, None)
        if widget:
            widget.removeEventFilter(self)
            layout = self._get_layout()
            layout.removeWidget(widget)
            widget.deleteLater()
            self.item_removed.emit(item_id)
            if self._selected_id == item_id:
                self._selected_id = None

    def get_widgets(self) -> dict[str, QWidget]:
        return self._widgets

    def get_widget(self, item_id: str) -> QWidget | None:
        return self._widgets.get(item_id)

    def get_selected_id(self) -> str | None:
        return self._selected_id

    def get_selected_widget(self) -> QWidget | None:
        return self._widgets.get(self._selected_id) if self._selected_id else None

    def set_selected(self, item_id: str):
        if item_id not in self._widgets:
            return

        self._selected_id = item_id

        for cid, widget in self._widgets.items():
            is_selected = (cid == item_id)
            widget.setProperty("selected", is_selected)
            widget.style().unpolish(widget)
            widget.style().polish(widget)
            for child in widget.findChildren(QWidget):
                child.style().unpolish(child)
                child.style().polish(child)
            widget.update()

            if hasattr(widget, "set_selected"):
                widget.set_selected(is_selected)

        self.item_selected.emit(item_id, self._widgets[item_id])

    def clear(self):
        for item_id in list(self._widgets.keys()):
            self.remove_widget(item_id)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.MouseButtonPress:
            for item_id, widget in self._widgets.items():
                if widget is watched:
                    self.set_selected(item_id)
                    break
        return super().eventFilter(watched, event)
