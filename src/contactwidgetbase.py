# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel

from avatartoolbutton import AvatarToolButton
from uciclient import UciClient
from uci_types import FunctionKey


class ContactWidgetBase(QFrame):
    def __init__(self, spacing: int, margins: tuple[int, int, int, int], parent=None):
        super().__init__(parent)

        self._h_layout = QHBoxLayout(self)
        self._h_layout.setSpacing(spacing)
        self._h_layout.setContentsMargins(*margins)

        self.toolButton_avatar = AvatarToolButton()
        self.toolButton_avatar.setEnabled(False)
        self._h_layout.addWidget(self.toolButton_avatar)

        self._info_layout = QVBoxLayout()
        self._info_layout.setSpacing(0)
        self._info_layout.setContentsMargins(0, 0, 0, 0)

        self.label_name = QLabel()
        self._info_layout.addWidget(self.label_name)

        self._h_layout.addLayout(self._info_layout)
        self._h_layout.setStretch(1, 1)

    def set_name(self, name: str):
        self.label_name.setText(name)

    def set_avatar_pixmap(self, bild: QPixmap | None):
        self.toolButton_avatar.set_avatar_pixmap(bild)

    def load_avatar(self, key: FunctionKey):
        bildname = key.imageHash or key.userState.avatarHash
        if bildname:
            path = UciClient.instance().get_avatar_path(bildname)
            if path:
                bild = QPixmap()
                if not bild.load(str(path)):
                    bild = None
                self.set_avatar_pixmap(bild)