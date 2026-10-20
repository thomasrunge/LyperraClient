# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QPropertyAnimation, QSequentialAnimationGroup
from PySide6.QtWidgets import QGraphicsOpacityEffect, QToolButton, QWidget


class BlinkToolButton(QToolButton):
    _DIM_OPACITY = 0.55
    _HALF_PERIOD_MS = 800

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._effect = QGraphicsOpacityEffect(self)
        self._effect.setOpacity(1.0)
        self.setGraphicsEffect(self._effect)

        dim = QPropertyAnimation(self._effect, b"opacity", self)
        dim.setDuration(self._HALF_PERIOD_MS)
        dim.setStartValue(1.0)
        dim.setEndValue(self._DIM_OPACITY)
        dim.setEasingCurve(QEasingCurve.Type.InOutSine)

        brighten = QPropertyAnimation(self._effect, b"opacity", self)
        brighten.setDuration(self._HALF_PERIOD_MS)
        brighten.setStartValue(self._DIM_OPACITY)
        brighten.setEndValue(1.0)
        brighten.setEasingCurve(QEasingCurve.Type.InOutSine)

        self._pulse = QSequentialAnimationGroup(self)
        self._pulse.addAnimation(dim)
        self._pulse.addAnimation(brighten)
        self._pulse.setLoopCount(-1)

        self.clicked.connect(self.stopBlink)

    def startBlink(self, msg: str) -> None:
        self.setToolTip(msg)
        if self._pulse.state() == QAbstractAnimation.State.Running:
            return
        self._effect.setOpacity(1.0)
        self._pulse.start()

    def stopBlink(self) -> None:
        if self._pulse.state() != QAbstractAnimation.State.Running:
            return
        self._pulse.stop()
        self._effect.setOpacity(1.0)
