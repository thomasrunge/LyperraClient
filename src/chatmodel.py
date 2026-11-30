# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6.QtCore import QEvent, QAbstractListModel, QSize, Qt, QModelIndex, QRect, QRectF
from PySide6.QtGui import QGuiApplication, QPainter, QColor, QFontMetrics, QPainterPath, QPen, QTextOption
from PySide6.QtWidgets import QToolTip, QStyledItemDelegate, QStyleOptionViewItem

from chatdatabase import StoredMessage


class LMessageModel(QAbstractListModel):
    def __init__(
            self,
            name: str,
            messages: list[StoredMessage] | None = None,
    ):
        super().__init__()
        self.name = name
        self.messages = messages or []

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        if role == Qt.ItemDataRole.DisplayRole:
            return self.messages[index.row()]

        return None

    def rowCount(self, parent=QModelIndex()):
        return len(self.messages)

    def add_message(self, message: StoredMessage):
        row = next(
            (i for i, current in enumerate(self.messages)
             if (message.timestamp, message.id) < (current.timestamp, current.id)),
            len(self.messages),
        )
        self.beginInsertRows(QModelIndex(), row, row)
        self.messages.insert(row, message)
        self.endInsertRows()


class LMessageDelegate(QStyledItemDelegate):
    BUBBLE_MAX_WIDTH_RATIO = 0.72
    BUBBLE_PADDING = 10
    BUBBLE_MARGIN = 8
    BUBBLE_RADIUS = 14
    NAME_HEIGHT = 16
    TIME_HEIGHT = 14

    OWN_BG = QColor("#0b93f6")
    OWN_FG = QColor("#ffffff")
    OTHER_BG = QColor("#e5e5ea")
    OTHER_FG = QColor("#000000")


    def _bubble_geometry(self, option, index):
        smsg: StoredMessage = index.data(Qt.ItemDataRole.DisplayRole)
        time_str = smsg.timestamp.astimezone().strftime("%d.%m.%Y %H:%M:%S")

        available_width = option.rect.width() - 2 * self.BUBBLE_MARGIN
        max_bubble_width = int(available_width * self.BUBBLE_MAX_WIDTH_RATIO)
        text_max_width = max_bubble_width - 2 * self.BUBBLE_PADDING

        font = option.font
        fm = QFontMetrics(font)

        text_rect = fm.boundingRect(
            QRect(0, 0, max(text_max_width, 1), 10_000),
            Qt.TextFlag.TextWordWrap,
            smsg.text,
        )
        text_width = min(max(text_rect.width(), 1), text_max_width)
        text_height = text_rect.height()

        bubble_width = text_width + 2 * self.BUBBLE_PADDING
        bubble_height = text_height + 2 * self.BUBBLE_PADDING

        total_height = bubble_height + self.NAME_HEIGHT + self.TIME_HEIGHT + 2 * self.BUBBLE_MARGIN

        return {
            "text": smsg.text,
            "is_own": smsg.is_own,
            "display_name": smsg.display_name or smsg.jid,
            "time_str": time_str,
            "text_width": text_width,
            "text_height": text_height,
            "bubble_width": bubble_width,
            "bubble_height": bubble_height,
            "total_height": total_height,
            "max_bubble_width": max_bubble_width,
        }

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        geo = self._bubble_geometry(option, index)
        width = option.rect.width() if option.rect.width() > 0 else 300
        return QSize(width, geo["total_height"])

    def editorEvent(self, event, model, option, index) -> bool:
        if event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton and index.isValid():
            geo = self._bubble_geometry(option, index)
            y = option.rect.top() + self.BUBBLE_MARGIN + self.NAME_HEIGHT
            if geo["is_own"]:
                bubble_x = option.rect.right() - self.BUBBLE_MARGIN - geo["bubble_width"]
            else:
                bubble_x = option.rect.left() + self.BUBBLE_MARGIN
            bubble = QRectF(bubble_x, y, geo["bubble_width"], geo["bubble_height"])
            if bubble.contains(event.position()):
                QGuiApplication.clipboard().setText(geo["text"])
                QToolTip.showText(event.globalPosition().toPoint(), "Kopiert")
        return super().editorEvent(event, model, option, index)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        textcolor = option.palette.color(option.palette.ColorRole.WindowText)
        name_ts_color = QColor(textcolor)
        name_ts_color.setAlpha(160)

        geo = self._bubble_geometry(option, index)
        is_own = geo["is_own"]

        y = option.rect.top() + self.BUBBLE_MARGIN

        name_font = painter.font()
        name_font.setPointSize(max(name_font.pointSize() - 1, 7))
        name_font.setBold(True)
        painter.setFont(name_font)
        painter.setPen(QPen(name_ts_color))

        if is_own:
            name_x = option.rect.right() - self.BUBBLE_MARGIN - self.BUBBLE_PADDING - geo["max_bubble_width"]
            name_align = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        else:
            name_x = option.rect.left() + self.BUBBLE_MARGIN + self.BUBBLE_PADDING
            name_align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        painter.drawText(
            QRect(name_x, y, geo["max_bubble_width"], self.NAME_HEIGHT),
            name_align,
            geo["display_name"],
        )
        y += self.NAME_HEIGHT

        if is_own:
            bubble_x = option.rect.right() - self.BUBBLE_MARGIN - geo["bubble_width"]
        else:
            bubble_x = option.rect.left() + self.BUBBLE_MARGIN

        bubble_rect = QRectF(bubble_x, y, geo["bubble_width"], geo["bubble_height"])

        path = QPainterPath()
        path.addRoundedRect(bubble_rect, self.BUBBLE_RADIUS, self.BUBBLE_RADIUS)
        painter.fillPath(path, self.OWN_BG if is_own else self.OTHER_BG)

        text_option = QTextOption(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        text_option.setWrapMode(QTextOption.WrapMode.WordWrap)
        painter.setPen(self.OWN_FG if is_own else self.OTHER_FG)
        painter.setFont(option.font)
        text_rect = QRectF(
            bubble_rect.left() + self.BUBBLE_PADDING,
            bubble_rect.top() + self.BUBBLE_PADDING,
            geo["text_width"],
            geo["text_height"],
        )
        painter.drawText(text_rect, geo["text"], text_option)

        y += geo["bubble_height"]

        time_font = painter.font()
        time_font.setPointSize(max(time_font.pointSize() - 2, 7))
        painter.setFont(time_font)
        painter.setPen(QPen(name_ts_color))
        time_advance = QFontMetrics(time_font).horizontalAdvance(geo["time_str"])
        if is_own:
            time_right = bubble_rect.right()
            time_x = min(bubble_rect.left(), time_right - time_advance)
            time_x = max(time_x, float(option.rect.left() + self.BUBBLE_MARGIN))
            time_width = time_right - time_x
        else:
            time_x = bubble_rect.left()
            time_right = max(bubble_rect.right(), time_x + time_advance)
            time_right = min(time_right, float(option.rect.right() - self.BUBBLE_MARGIN))
            time_width = time_right - time_x
        time_rect = QRectF(time_x, y, time_width, self.TIME_HEIGHT)
        align = Qt.AlignmentFlag.AlignRight if is_own else Qt.AlignmentFlag.AlignLeft
        painter.drawText(time_rect, align | Qt.AlignmentFlag.AlignVCenter, geo["time_str"])

        painter.restore()
