# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import asyncio
from datetime import datetime
from itertools import count

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QListView, QLineEdit

from chatclient import ChatClient
from chatwidget import ChatWidget
from chatmodel import LMessageModel
from chatdatabase import ChatDatabase, StoredMessage
from uciclient import UciClient
from uci_types import XmppMessage, XmppStatus, UserState, UserData
from genericcontainer import GenericContainerWidget


class ChatManager(QObject):
    log = Signal(str, str)
    send_requested = Signal(str, str)
    incoming_message = Signal(str, str)

    def __init__(
        self,
        container: GenericContainerWidget,
        list_view: QListView,
        input_line: QLineEdit,
        chatdb: ChatDatabase,
        parent=None,
    ):
        super().__init__(parent)
        self._container = container
        self._list_view = list_view
        self._input_line = input_line
        self._chatdb = chatdb

        self._chat_models: dict[str, LMessageModel] = {}
        self._userdata: dict[str, UserData] = {}

        # Ersatz, wenn die Chat-DB nicht verfügbar ist: Nachrichten nur anzeigen, nicht speichern
        self._memory_ids = count(1)
        self._memory_external_ids: set[str] = set()

        self._container.item_selected.connect(self._on_widget_selected)
        self._input_line.returnPressed.connect(self._on_send_requested)

    def _emit_log(self, tag: str, msg: str) -> None:
        self.log.emit(tag, msg)

    def _username_from_jid(self, jid: str) -> str:
        return f"{self._userdata[jid].firstName} {self._userdata[jid].lastName}" if jid in self._userdata else jid

    def _on_widget_selected(self, jid: str, widget) -> None:
        if jid not in self._chat_models:
            self._chat_models[jid] = LMessageModel(self._username_from_jid(jid))
        self._list_view.setModel(self._chat_models[jid])
        self._input_line.setEnabled(True)
        self._emit_log("CHAT", f"selected {jid}")

    def _ensure_chat_entry(self, jid: str, resource: str | None = None, *, select: bool = False) -> None:

        async def _chat_add(jid: str, resource: str | None = None):
            userstatelist: list[UserState] = []
            if jid not in self._userdata:
                uci_client = UciClient.instance()
                userdatalist: list[UserData] = await uci_client.search_user_data_by_jabberid(jid)
                if userdatalist:
                    userdata = userdatalist[0]
                    self._userdata[jid] = userdata
                    userstate: UserState = await uci_client.get_userstate(userdata.accountId, subscribe_to_user_state=True)
                    userstatelist.append(userstate)
                    self._emit_log("CHAT", f"OPEN {self._username_from_jid(jid)}, Account:{userstate.accountId}, Tel:{userstate.telephonyState.value}, Chat:{userstate.chatPresence.value}, DND={userstate.doNotDisturbSetting}   {userstate.chatPresenceMessage}")

            name = self._username_from_jid(jid)

            if jid not in self._chat_models:
                messages = self._chatdb.get_messages_for_jid(jid) if self._chatdb.is_available else []
                self._chat_models[jid] = LMessageModel(name, messages)

            widget = self._container.get_widget(jid)
            if widget is None:
                if resource is None:
                    chat_client = ChatClient.instance()
                    presence = chat_client.client_roster.presence(jid)
                    if presence:
                        resource = list(presence.keys())[0]

                widget = ChatWidget(name, jid)
                self._container.add_widget(jid, widget, select=select)
                self._emit_log("CHATWIDGET", name)
            else:
                widget.set_name(name)
                if select:
                    self._container.set_selected(jid)

            if resource:
                widget.set_resource(resource)

            msgs = self._chat_models[jid].messages
            if msgs:
                widget.set_last_timestamp(msgs[-1].timestamp)

            for userstate in userstatelist:
                self.handle_userstate_change(userstate)

        asyncio.ensure_future(_chat_add(jid, resource))

    def _append_message(self, jid: str, text: str, is_own: bool,
                        timestamp: datetime | None = None,
                        external_id: str | None = None) -> bool:
        name = self._username_from_jid(jid)
        if self._chatdb.is_available:
            message_id = self._chatdb.add_message(jid, text, is_own, timestamp, name, external_id)
            if message_id is None:
                return False
            stored = self._chatdb.get_message(message_id)
        else:
            stored = self._memory_message(jid, text, is_own, timestamp, name, external_id)
            if stored is None:
                return False
            # ohne DB kann _chat_add die Nachricht nicht nachladen: Modell gleich anlegen
            if jid not in self._chat_models:
                self._chat_models[jid] = LMessageModel(name)
        if jid in self._chat_models:
            self._chat_models[jid].add_message(stored)
        w = self._container.get_widget(jid)
        if w is not None:
            messages = self._chat_models.get(jid)
            w.set_last_timestamp(messages.messages[-1].timestamp if messages and messages.messages else stored.timestamp)
        return True

    def _memory_message(self, jid: str, text: str, is_own: bool, timestamp: datetime | None,
                        name: str, external_id: str | None) -> StoredMessage | None:
        """Baut eine Nachricht nur für die Anzeige. Doppelte external_id werden wie in der DB ignoriert."""
        if external_id is not None:
            if external_id in self._memory_external_ids:
                return None
            self._memory_external_ids.add(external_id)
        ts = ChatDatabase._normalize_timestamp(timestamp if timestamp is not None else datetime.now())
        return StoredMessage(id=next(self._memory_ids), jid=jid, display_name=name,
                             text=text, timestamp=ts, is_own=is_own)

    def _on_send_requested(self) -> None:
        text = self._input_line.text()
        if not text:
            return

        bare_jid = self._container.get_selected_id()
        if not bare_jid:
            return

        self.send_requested.emit(bare_jid, text)

    def open_chat(self, jid: str) -> None:
        self._ensure_chat_entry(jid, None, select=True)
        self._input_line.setEnabled(True)

    def handle_incoming_message(self, message: XmppMessage, *, notify: bool = True) -> bool:
        self._emit_log("CHATMESSAGE", f"<{message.jid}> ({message.timestamp}): {len(message.body)} Zeichen (ext-ID: {message.external_id})")

        self._ensure_chat_entry(message.jid, message.resource, select=False)

        is_new_incoming = False
        if message.body:
            added = self._append_message(
                message.jid,
                message.body,
                is_own=message.is_own,
                timestamp=message.timestamp,
                external_id=message.external_id
            )
            name = self._username_from_jid(message.jid)
            is_new_incoming = added and notify and not message.is_own
            if is_new_incoming:
                self.incoming_message.emit(message.jid, name)

        return is_new_incoming

    def handle_presence(self, status: XmppStatus) -> None:
        self._emit_log("PRESENCE", f"<{status.jid}>: {status.show} ({status.resource})")
        w = self._container.get_widget(status.jid)
        if w is None:
            return
        w.set_presence(status.show)
        if status.resource:
            w.set_resource(status.resource)

    def handle_userstate_change(self, state: UserState) -> None:
        jid = None
        for userdata in self._userdata.values():
            if userdata.accountId == state.accountId:
                jid = userdata.jabberId
                break

        if jid is None:
            return

        w = self.get_widget(jid)
        if w is None:
            return

        w.apply_user_state(state)

    def handle_outgoing_sent(self, jid: str, text: str, stanza_id: str) -> None:
        external_id = stanza_id if stanza_id else None
        if self._append_message(jid, text, True, external_id=external_id):
            if self._input_line.text() == text:
                self._input_line.setText("")

    def load_history_chats(self) -> None:
        if not self._chatdb.is_available:
            return
        for jid in self._chatdb.list_contacts():
            if jid in self._chat_models:
                continue
            messages = self._chatdb.get_messages_for_jid(jid)
            if not messages:
                continue
            self._ensure_chat_entry(jid, None, select=False)
            self._emit_log("CHAT", f"loaded history for {jid}")

    def get_widget(self, jid: str):
        return self._container.get_widget(jid)
