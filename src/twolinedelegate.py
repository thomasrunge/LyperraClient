# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6.QtCore import Qt, QRect, QModelIndex
from PySide6.QtGui import QFontMetrics, QFont, QPalette
from PySide6.QtWidgets import QApplication, QStyledItemDelegate, QStyle, QStyleOptionViewItem


class TwoLineDelegate(QStyledItemDelegate):

    def __init__(self, parent=None, second_line_point_size_delta=-2, spacing=2, margin=4):
        super().__init__(parent)
        self._size_delta = second_line_point_size_delta
        self._spacing = spacing
        self._margin = margin

    def _get_lines(self, index: QModelIndex):
        data = index.data(Qt.ItemDataRole.DisplayRole)
        if isinstance(data, (tuple, list)) and len(data) >= 2:
            return str(data[0]), str(data[1])

        return str(data or ""), ""

    def paint(self, painter, option: QStyleOptionViewItem, index: QModelIndex):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)

        opt.text = ""
        style = opt.widget.style() if opt.widget else option.widget.style() if hasattr(option, "widget") else None
        if style is None:
            style = QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)

        line1, line2 = self._get_lines(index)
        font1, font2 = self._fonts(opt.font)

        painter.save()

        rect = opt.rect.adjusted(self._margin, 0, -self._margin, 0)

        if opt.state & QStyle.StateFlag.State_Selected:
            color = opt.palette.color(QPalette.ColorRole.HighlightedText)
        else:
            color = opt.palette.color(QPalette.ColorRole.Text)

        painter.setPen(color)

        if line1.strip() in ("", "---"):
            # no first line: draw the second line in the original font size, vertically centered
            if line2:
                fm = QFontMetrics(font1)
                painter.setFont(font1)
                elided = fm.elidedText(line2, Qt.TextElideMode.ElideRight, rect.width())
                painter.drawText(rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided)
            painter.restore()
            return

        fm1 = QFontMetrics(font1)
        fm2 = QFontMetrics(font2)
        h1 = fm1.height()
        h2 = fm2.height()
        total_h = h1 + self._spacing + h2

        y = rect.y() + max(0, (rect.height() - total_h) // 2)

        painter.setFont(font1)
        painter.setPen(color)
        r1 = QRect(rect.x(), y, rect.width(), h1)
        elided1 = fm1.elidedText(line1, Qt.TextElideMode.ElideRight, r1.width())
        painter.drawText(r1, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided1)

        if line2:
            painter.setFont(font2)
            r2 = QRect(rect.x(), y + h1 + self._spacing, rect.width(), h2)
            elided2 = fm2.elidedText(line2, Qt.TextElideMode.ElideRight, r2.width())
            painter.drawText(r2, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided2)

        painter.restore()

    def _fonts(self, base_font: QFont):
        font1 = QFont(base_font)
        font2 = QFont(base_font)

        pixel_size = font2.pixelSize()

        if pixel_size > 0:
            font2.setPixelSize(max(1, pixel_size + self._size_delta))
        else:
            point_size = font2.pointSizeF()
            font2.setPointSizeF(max(1.0, point_size + self._size_delta))

        return font1, font2

    def get_content_height(self, font: QFont) -> int:
        font1, font2 = self._fonts(font)

        fm1 = QFontMetrics(font1)
        fm2 = QFontMetrics(font2)

        height = 2*self._margin + fm1.height() + self._spacing + fm2.height()

        return height
