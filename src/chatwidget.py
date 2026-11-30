# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QLabel

from contactwidgetbase import ContactWidgetBase
from uci_types import XmppShow, UserState


class ChatWidget(ContactWidgetBase):
    def __init__(self, name: str, chatid: str, parent=None):
        super().__init__(6, (6, 4, 6, 4), parent)

        self.setObjectName("ChatWidget")
        self._chatid = chatid
        self._resource = None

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

        self.toolButton_avatar.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.toolButton_avatar.setIcon(QIcon(":/SF/person2.svg"))

        self.set_name(name)
        self.label_name.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        self.label_letztenachricht = QLabel("")
        self.label_letztenachricht.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        font = self.label_letztenachricht.font()
        font.setPointSize(font.pointSize() - 1)
        self.label_letztenachricht.setFont(font)
        self.label_letztenachricht.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTrailing | Qt.AlignmentFlag.AlignVCenter)
        self._info_layout.addWidget(self.label_letztenachricht)

        self.label_client = QLabel()
        self.label_client.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        font = self.label_client.font()
        font.setPointSize(font.pointSize() - 1)
        self.label_client.setFont(font)
        self._info_layout.addWidget(self.label_client)

    def set_last_timestamp(self, ts: datetime):
        self.label_letztenachricht.setText(ts.astimezone().strftime('%d.%m.%Y'))

    def apply_user_state(self, ustate: UserState):
        self.toolButton_avatar.set_telefony_state(ustate.telephonyState)
        self.toolButton_avatar.set_chat_state(ustate.chatPresence)
        self.toolButton_avatar.set_do_not_disturb(ustate.doNotDisturbSetting)

    def set_presence(self, presence: XmppShow):
        self.toolButton_avatar.set_chat_state(presence.to_chat_presence())

    def set_resource(self, resource: str):
        self._resource = resource
        self.label_client.setText(resource)

    def get_chatid(self):
        if self._resource:
            return f"{self._chatid}/{self._resource}"
        return self._chatid
