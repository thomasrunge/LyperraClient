# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel

from avatartoolbutton import AvatarToolButton


class ChatWidget(QFrame):
    def __init__(self, name: str, chatid: str, parent=None):
        super().__init__(parent)

        self.setObjectName("ChatWidget")
        self._chatid = chatid

        self.setStyleSheet("""
            #ChatWidget {
                border-radius: 6px;
                background-color: transparent;
            }
            #ChatWidget:hover {
                background-color: rgba(0, 0, 0, 0.05);
            }
            #ChatWidget[selected="true"] {
                background-color: #F59C00;
                color: #FFFFFF;
            }
            #ChatWidget[selected="true"] QLabel {
                color: #FFFFFF;
            }
        """)

        h_layout = QHBoxLayout(self)
        h_layout.setSpacing(6)
        h_layout.setContentsMargins(6, 4, 6, 4)

        self.toolButton_avatar = AvatarToolButton()
        self.toolButton_avatar.setEnabled(False)
        self.toolButton_avatar.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.toolButton_avatar.setIcon(QIcon(":/SF/person2.svg"))
        h_layout.addWidget(self.toolButton_avatar)

        self.label_name = QLabel(name)
        self.label_name.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        h_layout.addWidget(self.label_name)

        self.label_letztenachricht = QLabel("")
        self.label_letztenachricht.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        font = self.label_letztenachricht.font()
        font.setPointSize(font.pointSize() - 2)
        self.label_letztenachricht.setFont(font)
        h_layout.addWidget(self.label_letztenachricht)

        h_layout.setStretch(1, 1)

    def set_meldung(self, meldung: str):
        self.label_name.setText(meldung)

    def set_last_timestamp(self, ts: int):
        dt = datetime.fromtimestamp(ts)
        self.label_letztenachricht.setText(dt.strftime('%d.%m.%Y'))

    def setAvatarPixmap(self, bild: QPixmap | None):
        self.toolButton_avatar.set_avatar_pixmap(bild)

    def get_chatid(self):
        return self._chatid
