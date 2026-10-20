# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6 import QtCore, QtWidgets


class DelayedLineEdit(QtWidgets.QLineEdit):
    valueChanged = QtCore.Signal(str)

    def __init__(self, parent: QtWidgets.QWidget):
        super().__init__(parent)
        self.delaySignalTimer = QtCore.QTimer(self)
        self.delaySignalTimer.setInterval(500)
        self.delaySignalTimer.timeout.connect(self.delayedSignalTimerTriggered)
        self.editingFinished.connect(self.delayedSignalTimerTriggered)
        self.textChanged.connect(self.delaySignalTimer.start)
        self.lastValue = None

    def delayedSignalTimerTriggered(self):
        self.delaySignalTimer.stop()
        new_text = self.text()
        if new_text != self.lastValue:
            self.valueChanged.emit(new_text)
            self.lastValue = new_text

    def clear(self):
        super().clear()
        self.delayedSignalTimerTriggered()

    def setText(self, text: str):
        super().setText(text)
        self.delayedSignalTimerTriggered()
