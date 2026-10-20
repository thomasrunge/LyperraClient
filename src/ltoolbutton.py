# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6 import QtCore, QtGui
from PySide6.QtWidgets import QToolButton


class LToolButton(QToolButton):
    ltriggered = QtCore.Signal(dict)

    def __init__(self, userdata: dict | None=None):
        super().__init__()
        self.clicked.connect(self._on_triggered)
        self.userdata = userdata

    def _on_triggered(self, triggered: QtGui.QAction):
        self.ltriggered.emit(self.userdata)

    def setUserData(self, userdata: dict | None):
        self.userdata = userdata

    def userdata(self):
        return self.userdata
