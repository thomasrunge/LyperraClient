# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import asyncio

from PySide6.QtCore import Signal, QSize, QTimer, QDateTime
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QToolButton

from avatartoolbutton import AvatarToolButton
from uciclient import UciClient
from utils import format_duration
from uci_types import ChatPresence, FunctionKey, FunctionKeyType, FunctionKeyState


class FunctionKeyWidget(QWidget):
    mail_clicked = Signal(str)
    chat_clicked = Signal(str)
    tel_clicked = Signal(str)
    button_clicked = Signal(str)

    ICONS = {
        FunctionKeyType.BUSY_LAMP_FIELD: ":/SF/person2.svg",
        FunctionKeyType.QUICK_DIAL: ":/SF/person2.svg",
        FunctionKeyType.SIGNAL_NUMBER: ":/SF/call_quality.svg",
        FunctionKeyType.DO_NOT_DISTURB: ":/SF/block.svg",
        FunctionKeyType.COMPLETION_OF_CALLS_TO_BUSY_SUBSCRIBER: ":/SF/add_call.svg",
        FunctionKeyType.FORWARD_CALL_UNCONDITIONAL: ":/SF/phone_forward.svg",
        FunctionKeyType.FORWARD_CALL_BUSY: ":/SF/phone_forward.svg",
        FunctionKeyType.FORWARD_CALL_NO_RESPONSE: ":/SF/phone_forward.svg",
        FunctionKeyType.FORWARD_NUMBER_UNCONDITIONAL: ":/SF/phone_forward.svg",
    }

    def __init__(self, key: FunctionKey):
        super().__init__()

        self._status_text1: str = ""
        self._status_text2: str = ""
        self._start_time: QDateTime | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._update_status_label)

        h_layout = QHBoxLayout()
        h_layout.setSpacing(4)
        h_layout.setContentsMargins(2, 2, 2, 2)

        self.toolButton_avatar = AvatarToolButton()
        self.toolButton_avatar.setEnabled(False)
        h_layout.addWidget(self.toolButton_avatar)

        v_layout = QVBoxLayout()

        self.label_name = QLabel()
        v_layout.addWidget(self.label_name)

        self.label_status1 = QLabel()
        self.label_status2 = QLabel()
        font = self.label_status1.font()
        font.setPointSize(font.pointSize() - 2)
        self.label_status1.setFont(font)
        self.label_status2.setFont(font)
        v_layout.addWidget(self.label_status1)
        v_layout.addWidget(self.label_status2)
        v_layout.setSpacing(0)

        h_layout.addLayout(v_layout)

        h2_layout = QHBoxLayout()

        if key.email:
            self.toolButton_mail = QToolButton()
            icon_mail = QIcon()
            icon_mail.addFile(u":/SF/mail.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
            self.toolButton_mail.setIcon(icon_mail)
            self.toolButton_mail.setToolTip(f"E-Mail senden an {key.email}")
            self.toolButton_mail.clicked.connect(lambda: self.mail_clicked.emit(key.email))
            h2_layout.addWidget(self.toolButton_mail)

        if key.chatId:
            self.toolButton_chat = QToolButton()
            icon_chat = QIcon()
            icon_chat.addFile(u":/SF/chat.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
            self.toolButton_chat.setIcon(icon_chat)
            self.toolButton_chat.setToolTip(f"Chat mit {key.chatId}")
            self.toolButton_chat.clicked.connect(lambda: self.chat_clicked.emit(key.chatId))
            h2_layout.addWidget(self.toolButton_chat)

        icon_tel = QIcon()
        icon_tel.addFile(u":/SF/call.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)

        tel: list[str] = [n for n in (
                key.internalPhoneNumber,
                key.phoneNumber,
                key.phoneNumber2,
                key.homePhoneNumber,
                key.mobilePhoneNumber,
                ) if n]
        if tel:
            for n, t in enumerate(tel):
                tb_tel = QToolButton()
                tb_tel.setIcon(icon_tel)
                tb_tel.setToolTip(f"Anrufen: {t}")
                tb_tel.clicked.connect(lambda checked=False, number=t: self.tel_clicked.emit(number))
                h2_layout.addWidget(tb_tel)
        else:
            if key.type == FunctionKeyType.QUICK_DIAL:
                tb_tel = QToolButton()
                tb_tel.setIcon(icon_tel)
                tb_tel.clicked.connect(lambda checked=False, fki=key.id: self.button_clicked.emit(fki))
                h2_layout.addWidget(tb_tel)
            self.toolButton_avatar.clicked.connect(
                lambda checked=False, fki=key.id: self.button_clicked.emit(fki))
            self.toolButton_avatar.setEnabled(True)

        h_layout.addLayout(h2_layout)
        h_layout.setStretch(1, 1)

        self.setLayout(h_layout)

        self.update_status(key)

    def update_status(self, key: FunctionKey):
        if key.type in self.ICONS:
            icon_avatar = QIcon()
            icon_avatar.addFile(self.ICONS[key.type], QSize(), QIcon.Mode.Normal, QIcon.State.Off)
            self.toolButton_avatar.setIcon(icon_avatar)
        bildname = key.imageHash or key.userState.avatarHash
        if bildname:
            p = UciClient.instance().get_avatar_path(bildname)
            if p:
                bild = QPixmap()
                if not bild.load(str(p)):
                    bild = None
                self.toolButton_avatar.set_avatar_pixmap(bild)
        self.toolButton_avatar.get_funtion_key_state(key.type)
        self.toolButton_avatar.set_function_key_state(key.state)
        self.toolButton_avatar.set_chat_state(key.userState.chatPresence)
        self.toolButton_avatar.set_do_not_disturb(key.userState.doNotDisturbSetting)

        self.set_name(key.name)

        if key.type == FunctionKeyType.BUSY_LAMP_FIELD:
            if key.state in (FunctionKeyState.ACTIVE, FunctionKeyState.FLASHY):
                async def _fetch_and_process(key: FunctionKey):
                    call_info_list = await UciClient.instance().get_call_info_for_key(key.id)
                    info1 = info2 = None
                    duration = 0
                    if len(call_info_list) > 1:
                        info1 = ",".join([f"{call_info.number}/{call_info.description}, Dauer {format_duration(call_info.duration)} ({call_info.state.value})"
                                             for call_info in call_info_list])
                        info2 = f"Anzahl Telefonate: {len(call_info_list)}"
                        duration = max(call_info.duration for call_info in call_info_list)
                    if len(call_info_list) == 1:
                        call_info = call_info_list[0]
                        info1 = call_info.number
                        info2 = call_info.description
                        duration = call_info.duration
                    self.set_meldung(info1, info2)

                    self._start_time = QDateTime.currentDateTime().addSecs(-max(0, duration))
                    if not self._timer.isActive():
                        self._timer.start()

                asyncio.ensure_future(_fetch_and_process(key))
            else:
                self._timer.stop()
                self._start_time = None
                self.set_meldung(key.userState.chatPresenceMessage if key.userState.chatPresenceMessage else "", "")

    def set_name(self, name: str):
        self.label_name.setText(name)

    def set_meldung(self, info1: str, info2: str):
        if not info2:
            self.setToolTip(info1)
        else:
            self.setToolTip(f"{info1} - {info2}")
        self._status_text1 = info1
        self._status_text2 = info2

        self._update_status_label()

    def _update_status_label(self):
        self.label_status1.setText(self._status_text1)

        if self._start_time is None:
            self.label_status2.setText(self._status_text2)
            return

        elapsed_secs = self._start_time.secsTo(QDateTime.currentDateTime())
        self.label_status2.setText(f"{self._status_text2} {format_duration(elapsed_secs)}")

    def setAvatarPixmap(self, bild: QPixmap | None):
        self.toolButton_avatar.set_avatar_pixmap(bild)

    def setBlfStatus(self, key_state: FunctionKeyState):
        self.toolButton_avatar.set_function_key_state(key_state)

    def setChatStatus(self, chat_state: ChatPresence):
        self.toolButton_avatar.set_chat_state(chat_state)

    def setDoNotDisturb(self, dnd: bool):
        self.toolButton_avatar.set_do_not_disturb(dnd)
