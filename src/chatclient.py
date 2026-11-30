# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later


from datetime import datetime, timezone, timedelta
import asyncio
import xml.etree.ElementTree as ET

from PySide6 import QtCore
from slixmpp import ClientXMPP
from slixmpp.stanza import Message

import utils
from uci_types import XmppMessage, XmppStatus, XmppShow

ARCHIVE_NS = "urn:xmpp:archive"
RSM_NS = "http://jabber.org/protocol/rsm"

KEEPALIVE_INTERVAL = 25
KEEPALIVE_TIMEOUT = 10

MAX_RECONNECT_WAIT = 15


class _ChatSignals(QtCore.QObject):
    connected = QtCore.Signal()
    disconnected = QtCore.Signal(object)
    chat_message_received = QtCore.Signal(XmppMessage)
    archived_message_received = QtCore.Signal(XmppMessage)
    archive_sync_finished = QtCore.Signal()
    presence_received = QtCore.Signal(XmppStatus)
    roster_change_received = QtCore.Signal(object)
    log = QtCore.Signal(str, str)


class ChatClient(ClientXMPP):
    _instance: "ChatClient | None" = None

    def __init__(
        self,
        login_id: str,
        password: str,
        domain: str,
        *,
        resource: str = "PyCHAT-Client",
        server: str | None = None,
        port: int = 5222,
    ):
        resource = utils.make_xmpp_resource(resource)
        jid = f"{login_id}@{domain}/{resource}"
        super().__init__(jid, password)
        ChatClient._instance = self

        self._archive_sync_task: asyncio.Task | None = None
        self._archive_stopping = False

        self.login_id = login_id
        self.domain = domain
        self.resource = resource
        self.server_host = server
        self.server_port = port

        self._signals = _ChatSignals()
        self.chat_message_received = self._signals.chat_message_received
        self.archived_message_received = self._signals.archived_message_received
        self.archive_sync_finished = self._signals.archive_sync_finished
        self.presence_received = self._signals.presence_received
        self.roster_change_received = self._signals.roster_change_received
        self.connected = self._signals.connected
        self.log = self._signals.log

        self.register_plugin("xep_0030")
        # XMPP-Ping als Keepalive: bei ausbleibender Antwort reconnectet slixmpp selbst
        self.register_plugin(
            "xep_0199",
            {"keepalive": True, "interval": KEEPALIVE_INTERVAL, "timeout": KEEPALIVE_TIMEOUT},
        )
        self.register_plugin("xep_0280")
        self.register_plugin("xep_0203")

        self.use_starttls = True
        self.force_starttls = True

        self.add_event_handler("session_start", self._on_session_start)
        self.add_event_handler("disconnected", self._on_disconnected)
        self.add_event_handler("connection_failed", self._on_connection_failed)
        self.add_event_handler("reconnect_delay", self._on_reconnect_delay)
        self.add_event_handler("message", self._on_xmpp_message)
        self.add_event_handler("presence", self._on_xmpp_presence)
        self.add_event_handler("roster_update", self._on_xmpp_roster_update)
        self.add_event_handler("carbon_received", self._on_carbon_received)
        self.add_event_handler("carbon_sent", self._on_carbon_sent)

    @classmethod
    def instance(cls) -> "ChatClient":
        if cls._instance is None:
            raise RuntimeError("ChatClient not running!")
        return cls._instance

    def _emit_log(self, tag: str, msg: str) -> None:
        self.log.emit(tag, msg)

    async def _on_session_start(self, _event):
        self._emit_log("CHAT", f"connected as {self.boundjid.full}")
        try:
            await self.get_roster()
        except Exception as ex:
            self._emit_log("CHAT", f"could not fetch roster: {ex}")
        self.send_presence(ppriority="5")
        self._emit_log("CHAT", "initial presence sent")

        try:
            await self["xep_0280"].enable()
            self._emit_log("CARBONS", "XEP-0280 Message Carbons enabled")
        except Exception as ex:
            self._emit_log("CARBONS", f"Failed to enable carbons: {ex}")

        self._signals.connected.emit()

    def reschedule_connection_attempt(self):
        future = super().reschedule_connection_attempt()
        # Die Wartezeit wird erst beim Start des neuen Versuchs gelesen, daher hier kappen
        self._connect_loop_wait = min(self._connect_loop_wait, MAX_RECONNECT_WAIT)
        return future

    def _on_connection_failed(self, reason) -> None:
        self._last_connect_error = reason

    def _on_reconnect_delay(self, seconds) -> None:
        reason = getattr(self, "_last_connect_error", "🤷")
        self._emit_log("CONNECT", f"{type(self).__name__}: Verbindung fehlgeschlagen ({reason}), nächster Versuch in {seconds} s")

    def _on_disconnected(self, event):
        self._emit_log("CHAT", f"disconnected: {event}")

    def _on_xmpp_message(self, msg) -> None:
        message = self._build_xmpp_message(msg)
        self._emit_log("CHAT", f"received message: {str(message)}")
        self.chat_message_received.emit(message)

    def _on_xmpp_presence(self, pres) -> None:
        if pres['type'] == 'unavailable':
            show = XmppShow.UNAVAILABLE
        else:
            show = pres['show'] or XmppShow.AVAILABLE

        status = XmppStatus.model_validate({
            'jid': pres['from'].bare,
            'resource': pres['from'].resource,
            'show': show,
            'status': pres['status'] or None,
            'priority': pres['priority'],
            'timestamp': datetime.now(timezone.utc),
        })
        self.presence_received.emit(status)

    def _on_xmpp_roster_update(self, iq) -> None:
        names: dict[str, str] = {}
        try:
            roster = iq['roster']
            items = roster.get('items', {}) or {}
            for bare_jid, data in items.items():
                if not bare_jid:
                    continue
                if data["name"]:
                    names[str(bare_jid)] = data["name"]
        except (KeyError, TypeError, AttributeError) as ex:
            self._emit_log("CHAT", f"could not parse roster update: {ex}")
        if names:
            self.roster_change_received.emit(names)

    def _on_carbon_received(self, msg):
        try:
            inner = msg["carbon_received"]
            if not isinstance(inner, Message):
                raise ValueError("carbon does not contain a message")
        except Exception:
            self._emit_log("CHAT", f"could not extract inner message from carbon_received (id={msg['id']}, from={msg['from']})")
            return
        message = self._build_xmpp_message(inner, fallback_stanza=msg, is_own=False)
        self._emit_log("CHAT", f"carbon received: {str(message)}")
        self.chat_message_received.emit(message)

    def _on_carbon_sent(self, msg):
        try:
            inner = msg["carbon_sent"]
            if not isinstance(inner, Message):
                raise ValueError("carbon does not contain a message")
        except Exception:
            self._emit_log("CHAT", f"could not extract inner message from carbon_sent (id={msg['id']}, from={msg['from']})")
            return
        message = self._build_xmpp_message(inner, fallback_stanza=msg, is_own=True)
        self._emit_log("CHAT", f"carbon sent: {str(message)}")
        self.chat_message_received.emit(message)

    def _extract_timestamp(self, stanza) -> datetime | None:
        for tag in ('{urn:xmpp:delay}delay', '{jabber:x:delay}x'):
            delay = stanza.xml.find(tag)
            if delay is None:
                delay = stanza.xml.find(f'./{{urn:xmpp:carbons:2}}sent/{{urn:xmpp:forward:0}}forwarded/{tag}')
            if delay is None:
                delay = stanza.xml.find(f'./{{urn:xmpp:carbons:2}}received/{{urn:xmpp:forward:0}}forwarded/{tag}')
            if delay is None:
                continue
            stamp = (delay.get('stamp') or '').strip()
            try:
                parsed = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
            except ValueError:
                continue
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        return None

    def _build_xmpp_message(
        self,
        msg: Message,
        fallback_stanza: Message | None = None,
        is_own: bool | None = None,
    ) -> XmppMessage:
        from_jid = msg['from']
        to_jid = msg['to']

        ts = self._extract_timestamp(msg)
        if ts is None and fallback_stanza is not None:
            ts = self._extract_timestamp(fallback_stanza)
        if ts is None:
            ts = datetime.now(timezone.utc)

        if is_own is None:
            is_own = bool(self.boundjid and from_jid.bare == self.boundjid.bare)
        chat_jid = to_jid.bare if is_own and to_jid else from_jid.bare

        return XmppMessage.model_validate({
            'jid': chat_jid,
            'resource': None if is_own else from_jid.resource,
            'to': to_jid.bare if to_jid else None,
            'body': msg['body'] or "",
            'type': msg['type'] or "chat",
            'thread': msg['thread'],
            'id': msg['id'],
            'timestamp': ts,
            'external_id': msg['id'] if msg['id'] else None,
            'is_own': is_own,
        })

    def send_chat(self, to_jid: str, text: str) -> str | None:
        if not self.is_connected():
            self._emit_log("CHAT", "ChatClient not connected")
            return None
        if not text:
            return None
        stanza = self.make_message(mto=to_jid, mbody=text, mtype="chat")
        stanza.send()
        self._emit_log("CHAT->", f"{to_jid}: id={stanza['id']} ({len(text)} Zeichen)")
        return stanza['id']

    def set_presence(self, show: str | None = None, status: str = "", priority: int = 5):
        if not self.is_connected():
            self._emit_log("CHAT", "ChatClient not connected")
            return

        presence = self.make_presence(
            pshow=show,
            pstatus=status,
            ppriority=priority,
        )
        presence.send()
        self._emit_log("CHAT", f"PRESENCE show={show} status={status} priority={priority}")

    def start(self) -> None:
        if self.server_host:
            self.connect((self.server_host, self.server_port))
        else:
            self.connect()

    async def stop(self) -> None:
        self.cancel_connection_attempt()
        self._archive_stopping = True
        try:
            task = self._archive_sync_task
            if task is not None:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            try:
                await self.disconnect()
            except Exception as ex:  # CancelledError bleibt durchgereicht
                self._emit_log("CHAT", f"disconnect failed: {ex}")
        finally:
            self._archive_stopping = False

    def get_jabber_id(self) -> str:
        return self.boundjid.bare

    def start_archive_sync(self, since: datetime | None = None):
        try:
            self.request_archive_sync(since)
        except Exception as ex:
            self._emit_log("ARCHIVE", f"start_archive_sync failed: {ex}")

    def request_archive_sync(self, since: datetime | None = None):
        if self._archive_stopping:
            self._emit_log("ARCHIVE", "client stopping, ignoring sync request")
            return
        if self._archive_sync_task is not None:
            self._emit_log("ARCHIVE", "sync already in progress, ignoring request")
            return

        self._emit_log("ARCHIVE", f"starting archive sync since {since} as {self.boundjid}")
        self._archive_sync_task = asyncio.create_task(self._run_archive_sync(since))
        self._archive_sync_task.add_done_callback(self._archive_sync_done)

    def _fmt_archive_ts(self, dt: datetime) -> str:
        if dt == datetime.max.replace(tzinfo=timezone.utc):
            return "9999-12-31T23:59:59.999Z"
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

    @staticmethod
    def _add_archive_rsm(parent, page_size: int, after_index: int) -> None:
        rsm = ET.SubElement(parent, f"{{{RSM_NS}}}set")
        ET.SubElement(rsm, f"{{{RSM_NS}}}max").text = str(page_size)
        if after_index:
            ET.SubElement(rsm, f"{{{RSM_NS}}}index").text = str(after_index)

    def _archive_sync_done(self, task: asyncio.Task) -> None:
        if self._archive_sync_task is not task:
            return
        self._archive_sync_task = None
        if task.cancelled():
            self._emit_log("ARCHIVE", "archive sync cancelled")
        elif task.exception() is not None:
            self._emit_log("ARCHIVE", f"archive sync failed: {task.exception()}")
        else:
            self._emit_log("ARCHIVE", "archive sync finished")
        self.archive_sync_finished.emit()

    @staticmethod
    def _archive_payload(iq, name: str):
        if iq.xml.get('type') == 'error':
            raise ValueError(f"archive {name} IQ returned an error")
        payload = iq.xml.find(f"{{{ARCHIVE_NS}}}{name}")
        if payload is None:
            raise ValueError(f"archive result without {name} payload")
        return payload

    @staticmethod
    def _archive_page(payload, requested_index: int, received: int, page_size: int):
        index = requested_index
        count = None
        rsm = payload.find(f"{{{RSM_NS}}}set")
        if rsm is not None:
            first = rsm.find(f"{{{RSM_NS}}}first")
            count_el = rsm.find(f"{{{RSM_NS}}}count")
            if first is not None and first.get('index') is not None:
                index = int(first.get('index'))
            if count_el is not None:
                count = int(count_el.text or '')
        if index < 0 or (count is not None and count < 0):
            raise ValueError("negative archive RSM index or count")
        if received and index < requested_index:
            raise ValueError("archive RSM index did not advance")
        after = index + received
        if count is not None and received and after > count:
            raise ValueError("archive RSM count is smaller than the returned page")
        more = bool(received) and (after < count if count is not None else received >= page_size)
        return index, after if more else None

    async def _run_archive_sync(self, since: datetime | None) -> None:
        index = 0
        while True:
            iq = self.make_iq_get()
            iq['id'] = self.new_id()
            request = ET.SubElement(iq.xml, f"{{{ARCHIVE_NS}}}list")
            if since is not None and since.year > 1970:
                request.set('start', self._fmt_archive_ts(since))
            self._add_archive_rsm(request, 30, index)

            response = await iq.send(timeout=25)
            payload = self._archive_payload(response, 'list')
            collections = payload.findall(f"{{{ARCHIVE_NS}}}chat")
            _, next_index = self._archive_page(payload, index, len(collections), 30)
            for collection in collections:
                partner = collection.get('with') or ''
                start = collection.get('start') or ''
                if not partner or not start:
                    raise ValueError("archive collection missing with or start")
                if '@chatrooms.' not in partner:
                    await self._retrieve_archive_collection(partner, start)
            if next_index is None:
                return
            index = next_index

    async def _retrieve_archive_collection(self, with_jid: str, start: str) -> None:
        if not with_jid:
            raise ValueError("archive collection has an empty contact JID")
        coll_dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
        if coll_dt.tzinfo is None:
            coll_dt = coll_dt.replace(tzinfo=timezone.utc)
        index = 0
        while True:
            iq = self.make_iq_get()
            iq['id'] = self.new_id()
            request = ET.SubElement(iq.xml, f"{{{ARCHIVE_NS}}}retrieve")
            request.set('with', with_jid)
            request.set('start', start)
            self._add_archive_rsm(request, 20, index)

            response = await iq.send(timeout=25)
            payload = self._archive_payload(response, 'chat')
            entries = [child for child in payload if child.tag in (f"{{{ARCHIVE_NS}}}from", f"{{{ARCHIVE_NS}}}to")]
            page_index, next_index = self._archive_page(payload, index, len(entries), 20)
            for offset, entry in enumerate(entries):
                body = entry.find(f"{{{ARCHIVE_NS}}}body")
                if body is None or not body.text:
                    continue
                message_id = entry.findtext(f"{{{ARCHIVE_NS}}}messageid")
                is_own = entry.tag == f"{{{ARCHIVE_NS}}}to"
                message = XmppMessage(
                    jid=with_jid,
                    resource=None,
                    to=with_jid if is_own else self.boundjid.bare,
                    body=body.text,
                    type='chat',
                    thread=None,
                    id=message_id,
                    timestamp=coll_dt + timedelta(seconds=int(entry.get('secs') or '0')),
                    external_id=message_id,
                    is_own=is_own,
                )
                self.archived_message_received.emit(message)
            if next_index is None:
                return
            index = next_index
