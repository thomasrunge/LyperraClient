# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from enum import Enum, auto

from PySide6.QtCore import Qt, QRectF, QSize
from PySide6.QtGui import QPainter, QPainterPath, QPixmap, QColor, QPen, QBrush
from PySide6.QtWidgets import QWidget, QToolButton, QSizePolicy, QStyle, QStyleOptionToolButton

from uci_types import FunctionKeyState, FunctionKeyType, TelephonyState, ChatPresence
import sf_rc


COLORMAPPING = {
    FunctionKeyState.INVALID: QColor("#3A3A3A"),
    FunctionKeyState.UNAVAILABLE: QColor("#5A656D"),
    FunctionKeyState.INACTIVE: QColor("#67BD21"),
    FunctionKeyState.FLASHY: QColor("#FFDB26"),
    FunctionKeyState.ACTIVE: QColor("#E40303"),
    FunctionKeyState.QUEUE_PAUSE: QColor("#95A5A6"),
    TelephonyState.ACTIVE: QColor("#E40303"),
    TelephonyState.UNAVAILABLE: QColor("#5A656D"),
    TelephonyState.AVAILABLE: QColor("#67BD21"),
    TelephonyState.RINGING: QColor("#FFDB26"),
    TelephonyState.QUEUE_PAUSE: QColor("#95A5A6"),
}


class AvatarShape(Enum):
    ROUND = auto()
    RECTANGULAR = auto()


class AvatarToolButton(QToolButton):

    AVATAR_SIZE = 64
    BORDER_WIDTH = 6
    BADGE_SIZE = 16
    BADGE_MARGIN = 2
    TEXT_MARGIN = 4
    RECT_RADIUS = 14


    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)

        self._pixmap = QPixmap(u":/SF/person2.svg")
        self._border_color = None
        self._show_dnd: bool = False
        self._function_key_type = FunctionKeyType.BUSY_LAMP_FIELD
        self._function_key_state: FunctionKeyState = FunctionKeyState.UNAVAILABLE
        self._chat_state: ChatPresence = ChatPresence.UNAVAILABLE
        self._avatar_shape: AvatarShape = AvatarShape.ROUND

        self._apply_shape_stylesheet()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAutoRaise(True)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._refresh_fixed_size()

    def set_avatar_shape(self, shape: AvatarShape) -> None:
        if shape != self._avatar_shape:
            self._avatar_shape = shape
            self._apply_shape_stylesheet()
            self.update()

    def _apply_shape_stylesheet(self) -> None:
        if self._avatar_shape == AvatarShape.ROUND:
            radius = self.AVATAR_SIZE / 2
        else:
            radius = self.RECT_RADIUS

        self.setStyleSheet(f"""
            QToolButton {{
                border-radius: {radius}px;
            }}
        """)

    def _avatar_path(self, rect: QRectF) -> QPainterPath:
        path = QPainterPath()
        if self._avatar_shape == AvatarShape.ROUND:
            path.addEllipse(rect)
        else:
            path.addRoundedRect(rect, self.RECT_RADIUS, self.RECT_RADIUS)
        return path

    def _show_text_area(self) -> bool:
        return (
            self.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonTextUnderIcon
            and bool(self.text())
        )

    def sizeHint(self) -> QSize:
        width = self.AVATAR_SIZE
        height = self.AVATAR_SIZE
        if self._show_text_area():
            height += self.TEXT_MARGIN + self.fontMetrics().height()
        return QSize(width, height)

    def _refresh_fixed_size(self) -> None:
        self.setFixedSize(self.sizeHint())
        self.update()

    def setText(self, text: str) -> None:
        super().setText(text)
        self._refresh_fixed_size()

    def setToolButtonStyle(self, style: Qt.ToolButtonStyle) -> None:
        super().setToolButtonStyle(style)
        self._refresh_fixed_size()

    def setIcon(self, icon) -> None:
        super().setIcon(icon)
        self.update()

    def set_avatar_pixmap(self, pixmap: QPixmap | None) -> None:
        if pixmap is None or pixmap.isNull():
            self._pixmap = QPixmap(u":/SF/person2.svg")
        else:
            self._pixmap = pixmap.scaled(
                self.AVATAR_SIZE-self.BORDER_WIDTH,
                self.AVATAR_SIZE-self.BORDER_WIDTH,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
        self.update()

    def _current_avatar_pixmap(self) -> QPixmap | None:
        return self._pixmap

    def get_funtion_key_state(self, function_key_type: FunctionKeyType) -> None:
        self._function_key_type = function_key_type
        if function_key_type in (FunctionKeyType.BUSY_LAMP_FIELD, FunctionKeyType.QUICK_DIAL):
            self.set_avatar_shape(AvatarShape.ROUND)
        else:
            self.set_avatar_shape(AvatarShape.RECTANGULAR)

    def set_function_key_state(self, function_key_state: FunctionKeyState) -> None:
        if self._function_key_type == FunctionKeyType.DO_NOT_DISTURB:
            if function_key_state == FunctionKeyState.INACTIVE:
                function_key_state = FunctionKeyState.UNAVAILABLE
        elif self._function_key_type == FunctionKeyType.SIGNAL_NUMBER:
            if function_key_state == FunctionKeyState.ACTIVE:
                function_key_state = FunctionKeyState.INACTIVE
            elif function_key_state == FunctionKeyState.INACTIVE:
                function_key_state = FunctionKeyState.UNAVAILABLE
        elif self._function_key_type == FunctionKeyType.FORWARD_NUMBER_UNCONDITIONAL:
            if function_key_state == FunctionKeyState.INACTIVE:
                function_key_state = FunctionKeyState.UNAVAILABLE

        new_color = COLORMAPPING[function_key_state]
        if new_color != self._border_color:
            self._border_color = new_color
            self.update()

    def set_telefony_state(self, telephony_state: TelephonyState) -> None:
        new_color = COLORMAPPING[telephony_state]
        if new_color != self._border_color:
            self._border_color = new_color
            self.update()

    def set_do_not_disturb(self, active: bool) -> None:
        self._show_dnd = active
        self._create_tooltip()
        self.update()

    def set_chat_state(self, chat_state: ChatPresence) -> None:
        if chat_state != self._chat_state:
            self._chat_state = chat_state
            self._create_tooltip()
            self.update()

    def _create_tooltip(self):
        m = ""
        if self._show_dnd:
            m = "Bitte nicht stören"
        elif self._chat_state in (ChatPresence.AVAILABLE, ChatPresence.FREE_FOR_CHAT):
            m = "Verfügbar"
        elif self._chat_state in (ChatPresence.AWAY, ChatPresence.EXTENDED_AWAY):
            m = "Nicht verfügbar"
        elif self._chat_state == ChatPresence.DO_NOT_DISTURB:
            m = "Bitte nicht stören"
        self.setToolTip(m)

    def _darken(self, color: QColor, factor: float = 0.75) -> QColor:
        return QColor(
            max(0, int(color.red() * factor)),
            max(0, int(color.green() * factor)),
            max(0, int(color.blue() * factor)),
            color.alpha(),
        )

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        opt = QStyleOptionToolButton()
        opt.initFrom(self)
        if self.isChecked():
            opt.state |= QStyle.StateFlag.State_On
        if self.isDown():
            opt.state |= QStyle.StateFlag.State_Sunken
        opt.toolButtonStyle = self.toolButtonStyle()

        avatar_rect = QRectF(0, 0, self.AVATAR_SIZE, self.AVATAR_SIZE)

        if self._show_text_area():
            opt.rect = avatar_rect.toRect()

        painter.save()
        self.style().drawPrimitive(
            QStyle.PrimitiveElement.PE_PanelButtonTool, opt, painter, self
        )
        painter.restore()

        pressed = self.isDown()
        extra_border = 1.5 if (self.underMouse() and not pressed) else 0.0
        border_width = self.BORDER_WIDTH + extra_border

        press_inset = 1.5 if pressed else 0.0
        inner_rect = avatar_rect.adjusted(
            border_width / 2 + press_inset,
            border_width / 2 + press_inset,
            -border_width / 2 - press_inset,
            -border_width / 2 - press_inset,
        )
        avatar_path = self._avatar_path(inner_rect)

        painter.save()
        painter.setClipPath(avatar_path)
        pixmap = self._current_avatar_pixmap()
        if pixmap is not None:
            x = (self.AVATAR_SIZE - pixmap.width()) / 2
            y = (self.AVATAR_SIZE - pixmap.height()) / 2
            painter.drawPixmap(int(x), int(y), pixmap)
        else:
            painter.setBrush(QBrush(QColor("#bdc3c7")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPath(avatar_path)
        if pressed:
            painter.setBrush(QBrush(QColor(0, 0, 0, 110)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPath(avatar_path)
        painter.restore()

        if self._border_color:
            border_color = self._darken(self._border_color) if pressed else self._border_color
            pen = QPen(border_color)
            pen.setWidthF(border_width)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(avatar_path)

        if self._show_dnd:
            self._draw_dnd_badge(painter)
        if self._chat_state != ChatPresence.UNAVAILABLE:
            self._draw_chat_status_badge(painter)

        if self.hasFocus():
            focus_rect = QRectF(1, 1, self.AVATAR_SIZE - 2, self.AVATAR_SIZE - 2)
            focus_path = self._avatar_path(focus_rect)
            focus_pen = QPen(QColor(52, 152, 219, 160))
            focus_pen.setWidthF(1.5)
            focus_pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(focus_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(focus_path)

        if self._show_text_area():
            text_rect = QRectF(
                0,
                self.AVATAR_SIZE + self.TEXT_MARGIN,
                self.width(),
                self.height() - self.AVATAR_SIZE - self.TEXT_MARGIN,
            )
            painter.setPen(self.palette().color(self.foregroundRole()))
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                self.text(),
            )

        painter.end()

    def _badge_rect_top_left(self) -> QRectF:
        size = self.BADGE_SIZE
        cx = 4*self.BADGE_MARGIN
        cy = 4*self.BADGE_MARGIN
        return QRectF(cx - size / 2, cy - size / 2, size, size)

    def _badge_rect_top_right(self) -> QRectF:
        size = self.BADGE_SIZE
        cx = self.AVATAR_SIZE - 4*self.BADGE_MARGIN
        cy = 4*self.BADGE_MARGIN
        return QRectF(cx - size / 2, cy - size / 2, size, size)

    def _draw_badge_background(self, painter: QPainter, badge_rect: QRectF) -> None:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor("#ffffff")))
        painter.drawEllipse(badge_rect)

    def _draw_dnd_badge(self, painter: QPainter) -> None:
        badge_rect = self._badge_rect_top_left()
        self._draw_badge_background(painter, badge_rect)

        painter.setBrush(QBrush(QColor("#e74c3c")))
        painter.setPen(Qt.PenStyle.NoPen)
        inset = badge_rect.adjusted(0.5, 0.5, -0.5, -0.5)
        painter.drawEllipse(inset)

        painter.setPen(QPen(QColor("#ffffff"), 1))
        bar_y = inset.center().y()
        painter.drawLine(inset.left() + 1.5, bar_y, inset.right() - 1.5, bar_y)

    def _draw_chat_status_badge(self, painter: QPainter) -> None:
        badge_rect = self._badge_rect_top_right()
        self._draw_badge_background(painter, badge_rect)

        inset = badge_rect.adjusted(0.5, 0.5, -0.5, -0.5)

        if self._chat_state == ChatPresence.AVAILABLE:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor("#2ecc71")))
            painter.drawEllipse(inset)

        elif self._chat_state == ChatPresence.AWAY:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor("#f39c12")))
            painter.drawEllipse(inset)

        elif self._chat_state == ChatPresence.DO_NOT_DISTURB:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor("#e74c3c")))
            painter.drawEllipse(inset)
            painter.setPen(QPen(QColor("#ffffff"), 1))
            bar_y = inset.center().y()
            painter.drawLine(inset.left() + 1.5, bar_y, inset.right() - 1.5, bar_y)
