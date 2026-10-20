# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from fcntl import FASYNC

from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QPointF, QRect, QVariantAnimation, Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import QStackedWidget, QWidget


class _EdgeShadow(QWidget):
    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._toward_top = True
        self._strength = 1.0
        self._alpha = 70
        self.hide()

    def configure(self, toward_top: bool, alpha: int) -> None:
        self._toward_top = toward_top
        self._alpha = alpha

    def setStrength(self, strength: float) -> None:
        self._strength = max(0.0, min(1.0, strength))
        self.update()

    def paintEvent(self, event) -> None:
        if self._strength <= 0.01:
            return
        painter = QPainter(self)
        height = self.height()
        if self._toward_top:
            gradient = QLinearGradient(0, 0, 0, height)
        else:
            gradient = QLinearGradient(0, height, 0, 0)
        gradient.setColorAt(0.0, QColor(0, 0, 0, 0))
        gradient.setColorAt(1.0, QColor(0, 0, 0, int(self._alpha * self._strength)))
        painter.fillRect(self.rect(), QBrush(gradient))
        painter.end()


class AnimatedStackedWidget(QStackedWidget):
    _DURATION_MS = 300
    _SHADOW_HEIGHT = 28
    _SHADOW_ALPHA = 70

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._is_active = False
        self._progress = 0.0
        self._direction = 1
        self._animating = False
        self._switching = False
        self._ignore_finished = False
        self._pending: int | None = None
        self._outgoing_widget: QWidget | None = None
        self._incoming_widget: QWidget | None = None
        self._shadow = _EdgeShadow(self)

        curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
        curve.addCubicBezierSegment(QPointF(0.22, 0.61), QPointF(0.36, 1.0), QPointF(1.0, 1.0))

        self._animation = QVariantAnimation(self)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.setDuration(self._DURATION_MS)
        self._animation.setEasingCurve(curve)
        self._animation.valueChanged.connect(self._set_progress)
        self._animation.finished.connect(self._on_animation_finished)

    def setActive(self, active: bool) -> None:
        self._is_active = active

    def setCurrentWidget(self, widget: QWidget) -> None:
        index = self.indexOf(widget)
        if index < 0:
            super().setCurrentWidget(widget)
            return
        self.setCurrentIndex(index)

    def setCurrentIndex(self, index: int) -> None:
        if index < 0 or index >= self.count() or not self._is_active:
            super().setCurrentIndex(index)
            return
        if self._switching:
            self._pending = index
            return
        if index == self.currentIndex():
            return
        if not self._can_animate():
            self._settle()
            super().setCurrentIndex(index)
            return
        self._begin(index)

    def hideEvent(self, event) -> None:
        self._settle()
        super().hideEvent(event)

    def resizeEvent(self, event) -> None:
        # Geometry driven by hand does not survive a resize, so land first.
        self._settle()
        super().resizeEvent(event)

    def _can_animate(self) -> bool:
        rect = self.contentsRect()
        return (
            self.isVisible()
            and rect.width() > 1
            and rect.height() > 1
            and self.currentWidget() is not None
        )

    def _begin(self, index: int) -> None:
        self._settle()

        outgoing = self.currentWidget()
        direction = 1 if index > self.currentIndex() else -1

        self._switching = True
        try:
            super().setCurrentIndex(index)
        finally:
            self._switching = False

        incoming = self.currentWidget()
        if incoming is None or outgoing is None or incoming is outgoing:
            self._settle()
            return

        self._direction = direction
        self._outgoing_widget = outgoing
        self._incoming_widget = incoming
        self._progress = 0.0
        self._animating = True

        rect = self.contentsRect()
        outgoing.setGeometry(QRect(rect.topLeft(), rect.size()))
        incoming.setGeometry(QRect(rect.topLeft(), rect.size()))
        outgoing.show()
        incoming.show()
        incoming.raise_()

        self._shadow.configure(direction > 0, self._SHADOW_ALPHA)
        self._shadow.setStrength(1.0)
        self._shadow.show()
        self._shadow.raise_()

        self._apply_positions()

        pending = self._pending
        self._pending = None
        if pending is not None and pending != self.currentIndex():
            self._begin(pending)
            return

        self._animation.start()

    def _apply_positions(self) -> None:
        if not self._animating:
            return
        outgoing = self._outgoing_widget
        incoming = self._incoming_widget
        if outgoing is None or incoming is None:
            return

        rect = self.contentsRect()
        height = rect.height()
        shift = int(round(height * self._progress))
        if self._direction > 0:
            out_y = rect.y() - shift
            in_y = rect.y() + height - shift
            boundary = in_y
            shadow_y = boundary - self._SHADOW_HEIGHT
        else:
            out_y = rect.y() + shift
            in_y = rect.y() - height + shift
            boundary = in_y + height
            shadow_y = boundary

        outgoing.move(rect.x(), out_y)
        incoming.move(rect.x(), in_y)
        self._shadow.setGeometry(QRect(rect.x(), shadow_y, rect.width(), self._SHADOW_HEIGHT))
        self._shadow.setStrength(1.0 - self._progress)
        self._shadow.raise_()

    def _set_progress(self, value: float) -> None:
        self._progress = float(value)
        self._apply_positions()

    def _on_animation_finished(self) -> None:
        if self._ignore_finished:
            return
        self._settle()

    def _stop_animation(self) -> None:
        if self._animation.state() != QAbstractAnimation.State.Running:
            return
        self._ignore_finished = True
        self._animation.stop()
        self._ignore_finished = False

    def _settle(self) -> None:
        """End any running slide and leave the current page in its place."""
        self._stop_animation()
        self._pending = None
        was_animating = self._animating
        self._animating = False
        self._progress = 0.0
        self._shadow.hide()

        outgoing = self._outgoing_widget
        incoming = self._incoming_widget
        self._outgoing_widget = None
        self._incoming_widget = None

        if not was_animating:
            current = self.currentWidget()
            if current is not None and not current.isVisible():
                current.show()
            return

        rect = self.contentsRect()
        current = self.currentWidget()
        for widget in (outgoing, incoming):
            if widget is None:
                continue
            widget.setGeometry(QRect(rect.topLeft(), rect.size()))
            if widget is not current:
                widget.hide()
        if current is not None:
            current.show()
        layout = self.layout()
        if layout is not None:
            layout.activate()
