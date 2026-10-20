# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6 import QtCore
from PySide6.QtWidgets import QCheckBox

from typing import Any


class LCheckBox(QCheckBox):
    lcheckStateChanged = QtCore.Signal(bool, Any)

    def __init__(self, text: str="", state: bool=False, userdata: Any | None=None):
        super().__init__(text)
        self.setCheckStateB(state)
        self.checkStateChanged.connect(self.on_state_change)
        self.userdata = userdata

    def setCheckStateB(self, state: bool):
        self.blockSignals(True)
        self.setCheckState(QtCore.Qt.CheckState.Checked if state else QtCore.Qt.CheckState.Unchecked)
        self.blockSignals(False)

    def on_state_change(self, state: bool):
        self.lcheckStateChanged.emit(state == QtCore.Qt.CheckState.Checked, self.userdata)

    def userdata(self):
        return self.userdata
