#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import asyncio
import base64
from enum import Enum, auto
import hashlib
import ssl
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, time, timezone
from pathlib import Path
from typing import Any

from PySide6 import QtCore
from slixmpp import JID, ClientXMPP
from slixmpp.exceptions import IqError
from slixmpp.stanza import Iq, StreamError
from slixmpp.xmlstream.handler import Callback
from slixmpp.xmlstream.matcher import MatchXPath

import utils
from uci_types import (Call, CallInfo, CallList, CallListEntry, CallListEntryDirection, CallListEntryResult,
                       ConferenceCall, GroupRestriction, GroupSetting, FunctionKey, FunctionKeyType, Image,
                       UserState, OrderDirection, RedirectSetting, SoftPhoneSetting, SoftPhoneConfig,
                       SoftPhoneRegistrationInfo, SoftPhoneNatType, CallListEntryProperties, PhoneNumber,
                       MessageWaitingIndicationInfo, UserData, UserDataSearchType)

# based on Java-Demo-Client (https://knowledge.starface.de/pages/viewpage.action?pageId=46564626)
# and API description (https://api.starface.de/)

RPC_NS = "jabber:iq:rpc"
UCI_SERVER_USER = "starface.xmpp.uci"
UCI_SERVER_RESOURCE = "STARFACE"

KEEPALIVE_INTERVAL = 25.0
KEEPALIVE_TIMEOUT = 10.0

MAX_RECONNECT_WAIT = 15

class Period(Enum):
    ALL = auto()
    TODAY = auto()
    DAYS_7 = auto()
    DAYS_30 = auto()

class CallPresets(Enum):
    ALL = "all"
    INBOUND = "inbound"
    OUTBOUND = "outbound"
    MISSED = "missed"
    ANSWERED = "answered"

EPOCH = datetime(1970, 1, 1, 0, 0, 0)
FAR_FUTURE = datetime(2099, 12, 31, 23, 59, 59)

def _local(tag: str) -> str:
    return tag.split("}")[-1] if "}" in tag else tag

def xmlrpc_value(obj: Any) -> ET.Element:
    val = ET.Element("value")
    if obj is None:
        ET.SubElement(val, "string").text = ""
    elif isinstance(obj, bool):
        ET.SubElement(val, "boolean").text = "1" if obj else "0"
    elif isinstance(obj, int) and not isinstance(obj, bool):
        ET.SubElement(val, "int").text = str(obj)
    elif isinstance(obj, float):
        ET.SubElement(val, "double").text = str(obj)
    elif isinstance(obj, bytes):
        ET.SubElement(val, "base64").text = base64.b64encode(obj).decode("ascii")
    elif isinstance(obj, str):
        ET.SubElement(val, "string").text = obj
    elif isinstance(obj, datetime):
        ET.SubElement(val, "dateTime.iso8601").text = obj.strftime("%Y-%m-%dT%H:%M:%S")
    elif isinstance(obj, (list, tuple)):
        arr = ET.SubElement(val, "array")
        data = ET.SubElement(arr, "data")
        for item in obj:
            data.append(xmlrpc_value(item))
    elif isinstance(obj, dict):
        st = ET.SubElement(val, "struct")
        for k, v in obj.items():
            member = ET.SubElement(st, "member")
            ET.SubElement(member, "name").text = str(k)
            member.append(xmlrpc_value(v))
    else:
        ET.SubElement(val, "string").text = str(obj)
    return val

def parse_xmlrpc_value(value_el: ET.Element | None) -> Any:
    if value_el is None:
        return None
    children = list(value_el)
    if not children:
        return value_el.text or ""

    child = children[0]
    tag = _local(child.tag)

    if tag in ("int", "i4"):
        return int(child.text or "0")
    if tag == "boolean":
        return (child.text or "").strip() in ("1", "true", "True")
    if tag == "double":
        return float(child.text or "0")
    if tag in ("string", "dateTime.iso8601"):
        return child.text or ""
    if tag == "base64":
        raw = (child.text or "").strip()
        try:
            return base64.b64decode(raw)
        except Exception:
            return raw
    if tag == "array":
        data = next((c for c in child if _local(c.tag) == "data"), None)
        if data is None:
            return []
        return [parse_xmlrpc_value(v) for v in data if _local(v.tag) == "value"]
    if tag == "struct":
        result: dict[str, Any] = {}
        for member in child:
            if _local(member.tag) != "member":
                continue
            name_el = next((m for m in member if _local(m.tag) == "name"), None)
            val_el = next((m for m in member if _local(m.tag) == "value"), None)
            if name_el is not None:
                result[name_el.text or ""] = parse_xmlrpc_value(val_el)
        return result
    return child.text or ""

def parse_method_response(query_el: ET.Element):
    mr = next((c for c in query_el if _local(c.tag) == "methodResponse"), None)
    if mr is None:
        return False, "no methodResponse"
    fault = next((c for c in mr if _local(c.tag) == "fault"), None)
    params = next((c for c in mr if _local(c.tag) == "params"), None)
    if fault is not None:
        val = next((c for c in fault if _local(c.tag) == "value"), None)
        return False, parse_xmlrpc_value(val)
    if params is None:
        return True, None
    param = next((c for c in params if _local(c.tag) == "param"), None)
    if param is None:
        return True, None
    val = next((c for c in param if _local(c.tag) == "value"), None)
    return True, parse_xmlrpc_value(val)

def parse_method_call(query_el: ET.Element):
    mc = next((c for c in query_el if _local(c.tag) == "methodCall"), None)
    if mc is None:
        return None, []
    method = "?"
    params_el = None
    for c in mc:
        t = _local(c.tag)
        if t == "methodName":
            method = c.text or "?"
        elif t == "params":
            params_el = c
    args: list[Any] = []
    if params_el is not None:
        for p in params_el:
            if _local(p.tag) != "param":
                continue
            val = next((c for c in p if _local(c.tag) == "value"), None)
            args.append(parse_xmlrpc_value(val))
    return method, args

class _UciSignals(QtCore.QObject):
    connected = QtCore.Signal()
    disconnected = QtCore.Signal(object)
    ready = QtCore.Signal()
    error_occurred = QtCore.Signal(str)
    function_keys_changed = QtCore.Signal(object)
    function_key_state_changed = QtCore.Signal(object)
    call_state_changed = QtCore.Signal(object)
    new_call_entry = QtCore.Signal(object)
    user_state_changed = QtCore.Signal(object)
    conference_state_changed = QtCore.Signal(object)
    group_settings_changed = QtCore.Signal(object)
    redirect_settings_changed = QtCore.Signal(object)
    phones_changed = QtCore.Signal(object)
    primary_phone_changed = QtCore.Signal(str)
    avatar_ready = QtCore.Signal(str, object)
    soft_phone_registered = QtCore.Signal(object)
    connection_reset = QtCore.Signal()
    log = QtCore.Signal(str, str)

class UciClient(ClientXMPP):
    # STARFACE-UCI over XMPP (XEP-0009).
    _instance: "UciClient | None" = None

    def __init__(
        self,
        login_id: str,
        password: str,
        domain: str,
        *,
        resource: str = "PyUCI-Client",
        server: str | None = None,
        port: int = 5222,
        avatar_dir: str | Path = "avatars",
    ):
        resource = utils.make_xmpp_resource(resource)
        jid = f"uci-{login_id}@{domain}/{resource}"
        super().__init__(jid, password)
        UciClient._instance = self

        self.resource = resource
        self.login_id = login_id
        self.domain = domain
        self.server_host = server
        self.server_port = port
        self.server_jid = f"{UCI_SERVER_USER}@{domain}/{UCI_SERVER_RESOURCE}"
        self._server_bare_jid = JID(self.server_jid).bare
        self.avatar_dir = Path(avatar_dir)
        self.account_id: int | None = None

        self._signals = _UciSignals()
        self.server_connected = self._signals.connected
        self.server_disconnected = self._signals.disconnected
        self.ready = self._signals.ready
        self.error_occurred = self._signals.error_occurred
        self.function_keys_changed = self._signals.function_keys_changed
        self.function_key_state_changed = self._signals.function_key_state_changed
        self.call_state_changed = self._signals.call_state_changed
        self.new_call_entry = self._signals.new_call_entry
        self.user_state_changed = self._signals.user_state_changed
        self.conference_state_changed = self._signals.conference_state_changed
        self.group_settings_changed = self._signals.group_settings_changed
        self.redirect_settings_changed = self._signals.redirect_settings_changed
        self.phones_changed = self._signals.phones_changed
        self.primary_phone_changed = self._signals.primary_phone_changed
        self.avatar_ready = self._signals.avatar_ready
        self.soft_phone_registered = self._signals.soft_phone_registered
        self.connection_reset = self._signals.connection_reset
        self.log = self._signals.log

        self.avatar_cache: dict[str, Path] = {}
        self._ready = False
        self._session_started = False
        self._stopping = False
        self._stream_error_condition: str | None = None
        self._keepalive_task: asyncio.Task | None = None

        self.avatar_dir.mkdir(parents=True, exist_ok=True)
        self._scan_existing_avatars()

        self.register_plugin("xep_0030")
        self.register_plugin("xep_0199")

        self.use_starttls = True
        self.force_starttls = True

        self.add_event_handler("session_start", self._on_session_start)
        self.add_event_handler("disconnected", self._on_disconnected)
        self.add_event_handler("stream_error", self._on_stream_error)
        self.add_event_handler("connection_failed", self._on_connection_failed)
        self.add_event_handler("reconnect_delay", self._on_reconnect_delay)

        self.register_handler(
            Callback(
                "uci_rpc_iq",
                MatchXPath(f"{{jabber:client}}iq/{{{RPC_NS}}}query"),
                self._on_rpc_iq,
            )
        )

    @classmethod
    def instance(cls) -> "UciClient":
        if cls._instance is None:
            raise RuntimeError("UciClient not running!")
        return cls._instance

    def start(self) -> None:
        if self.server_host:
            self.connect((self.server_host, self.server_port))
        else:
            self.connect()

    def stop(self) -> None:
        self._stopping = True
        self.cancel_connection_attempt()

        async def _stop():
            try:
                if self.is_connected() and self._ready:
                    await self.rpc_call("ucp.v30.requests.connection.logout")
            except Exception:
                pass
            await self.disconnect()

        if self.loop and self.loop.is_running():
            asyncio.ensure_future(_stop(), loop=self.loop)
        else:
            self.disconnect()

    def _emit_log(self, tag: str, msg: str) -> None:
        self.log.emit(tag, msg)

    def _emit_error(self, msg: str) -> None:
        self._emit_log("ERROR", msg)
        self.error_occurred.emit(msg)

    async def _on_session_start(self, _event) -> None:
        self._session_started = True
        self._emit_log("SESSION", f"connected as {self.boundjid.full}")

        try:
            await self.rpc_call("ucp.v30.requests.connection.login")
            self._emit_log("LOGIN", "OK")
            self.send_presence(ppriority=50, pstatus="LyperraClient")

            self.server_connected.emit()

            for svc in (
                "ucp.v30.events.call",
                "ucp.v30.events.callList",
                "ucp.v30.events.connection",
                "ucp.v30.events.functionKey",
                "ucp.v30.events.group",
                "ucp.v30.events.phone",
                "ucp.v30.events.redirect",
                "ucp.v30.events.userState",
                "ucp.v30.events.conferencecall",
            ):
                try:
                    await self.rpc_call(
                        "ucp.v30.requests.service.subscribeEvents", svc
                    )
                    self._emit_log("SUBSCRIBE", svc)
                except Exception as ex:
                    self._emit_log("SUBSCRIBE", f"{svc} failed: {ex}")

            try:
                await self.get_roster()
            except Exception:
                pass
            self.send_presence()

            await self._load_own_state()
            await self._load_own_groups()
            await self._load_own_phones()
            await self._load_redirect_settings()
            await self._load_own_function_keys()
            await self._load_active_calls()

            self._ready = True
            self._emit_log("READY", "Client ready!")
            self.ready.emit()

            self._keepalive_task = self.loop.create_task(self._keepalive_loop())
        except Exception as ex:
            self._emit_error(f"{type(ex).__name__}: {ex}")
            await self.disconnect()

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

    def _on_stream_error(self, error: StreamError) -> None:
        self._stream_error_condition = error["condition"]
        self._emit_log("STREAM ERROR", str(error["condition"]))

    def _on_disconnected(self, event) -> None:
        established = self._ready or self._session_started
        tls_record_mac_error = (
            isinstance(event, ssl.SSLError)
            and "DECRYPTION_FAILED_OR_BAD_RECORD_MAC" in str(event)
        )
        taken_over = (
            not self._stopping
            and established
            and (
                self._stream_error_condition == "conflict"
                or tls_record_mac_error
            )
        )
        self._ready = False
        self._session_started = False
        self._stream_error_condition = None
        task, self._keepalive_task = self._keepalive_task, None
        if task is not None and task is not asyncio.current_task():
            task.cancel()
        if taken_over:
            self._emit_log("SESSION", "taken over by another LyperraClient")
            self.connection_reset.emit()
        self._emit_log("DISCONNECTED", str(event))
        if self._stopping:
            return
        self.server_disconnected.emit(event)

    async def rpc_call(self, method: str, *params, timeout: float = 30.0) -> Any:
        iq = self.Iq()
        iq["type"] = "set"
        iq["to"] = self.server_jid
        iq["id"] = str(uuid.uuid4())

        query = ET.Element(f"{{{RPC_NS}}}query")
        mc = ET.SubElement(query, "methodCall")
        ET.SubElement(mc, "methodName").text = method
        if params:
            params_el = ET.SubElement(mc, "params")
            for p in params:
                param_el = ET.SubElement(params_el, "param")
                param_el.append(xmlrpc_value(p))
        iq.append(query)

        resp = await iq.send(timeout=timeout)
        query_resp = resp.xml.find(f"{{{RPC_NS}}}query")
        if query_resp is None:
            query_resp = resp.xml.find("query")
        if query_resp is None:
            raise RuntimeError(f"no query in response for {method}")

        ok, result = parse_method_response(query_resp)
        if not ok:
            raise RuntimeError(f"RPC fault: {result}")
        return result

    async def _keepalive_loop(self) -> None:
        while self._ready:
            await asyncio.sleep(KEEPALIVE_INTERVAL)
            if not self._ready:
                break
            try:
                await self.rpc_call(
                    "ucp.v30.requests.connection.keepAlive",
                    timeout=KEEPALIVE_TIMEOUT,
                )
            except (IqError, RuntimeError) as ex:
                # Der Server hat geantwortet (Fehler bzw. RPC-Fault), die Verbindung lebt
                self._emit_log("KEEPALIVE ERROR", str(ex))
            except Exception as ex:
                # Keine Antwort (IqTimeout, Socket weg): Verbindung ist tot,
                # z.B. nach VPN-Abbruch. Hart schliessen, damit "disconnected"
                # feuert und der Reconnect in LyperraClient._on_tick greift.
                if not self._ready or self._stopping:
                    break
                self._emit_log(
                    "KEEPALIVE",
                    f"keine Antwort ({type(ex).__name__}), Verbindung wird getrennt",
                )
                self.disconnect(wait=0.0, reason="Keepalive timeout")
                break

    async def _load_own_state(self) -> None:
        data = await self.rpc_call("ucp.v30.requests.userState.getUserState")
        self._handle_user_state(data, itsme=True)

    async def _load_own_groups(self) -> None:
        data = await self.rpc_call("ucp.v30.requests.group.getGroupSettings")
        self._handle_group_settings_changed(data)

    async def _load_own_phones(self) -> None:
        data = await self.rpc_call("ucp.v30.requests.phone.getPhoneIds")
        self._handle_phones_changed(data)

        data = await self.rpc_call("ucp.v30.requests.phone.getPrimaryPhoneId")
        self._handle_primary_phone_changed(data)

    async def _load_own_function_keys(self) -> None:
        data = await self.rpc_call("ucp.v30.requests.functionKey.getFunctionKeys")
        self._handle_function_keys(data)

    async def _load_redirect_settings(self) -> None:
        data = await self.rpc_call("ucp.v30.requests.redirect.getRedirectSettings", "", "", "", "")
        self._handle_redirect_settings_changed(data)

    async def press_function_key(self, function_key_id: str) -> None:
        await self.rpc_call("ucp.v30.requests.functionKey.pressKey",function_key_id, [])

    async def _load_active_calls(self) -> None:
        callids = await self.rpc_call("ucp.v30.requests.call.getCallIds")
        if not callids:
            return
        self._emit_log("LOADCALLS", f"found {len(callids)} active call(s), loading...")
        for callid in callids:
            self._emit_log("LOADCALLS", f"loading call {callid}...")
            call = await self.rpc_call("ucp.v30.requests.call.getCallState", callid)
            self._handle_call_state(call)
        self._emit_log("LOADCALLS", "done loading active calls")

    async def place_call(self, number: str, phone_id: str = "") -> str:
        number = (number or "").strip()
        if not number:
            raise ValueError("destination number required")
        result = await self.rpc_call("ucp.v30.requests.call.placeCallWithPhone", number, phone_id, "",)
        return str(result) if result else ""

    def _scan_existing_avatars(self) -> None:
        for p in self.avatar_dir.glob("*"):
            if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
                self.avatar_cache[p.stem] = p

    def get_avatar_path(self, image_hash: str) -> Path | None:
        if not image_hash:
            return None
        p = self.avatar_cache.get(image_hash)
        return p if p and p.exists() else None

    async def _get_image_for_key(self, key_id: str) -> Image | None:
        try:
            res = await self.rpc_call("ucp.v30.requests.functionKey.getImageForKey", key_id)
            return Image.model_validate(res) if res else None
        except Exception as ex:
            self._emit_log("IMAGE", f"getImageForKey({key_id}): {ex}")
            return None

    async def _get_image_of_hash(self, image_hash: str) -> Image | None:
        try:
            res = await self.rpc_call("ucp.v30.requests.call.getImageOfHash", image_hash)
            return Image.model_validate(res) if res else None
        except Exception as ex:
            self._emit_log("IMAGE", f"getImageOfHash({image_hash[:12]}): {ex}")
            return None

    async def ensure_avatar(self, image_hash: str, key_id: str | None = None) -> Path | None:
        if not image_hash:
            return None

        existing = self.get_avatar_path(image_hash)
        if existing:
            return existing

        img = None
        if key_id:
            img = await self._get_image_for_key(key_id)
        if img is None:
            img = await self._get_image_of_hash(image_hash)
        if not img or not img.data or not img.hash:
            return None

        ext = "jpg"
        if "png" in img.mimeType:
            ext = "png"
        elif "gif" in img.mimeType:
            ext = "gif"
        elif "webp" in img.mimeType:
            ext = "webp"

        path = self.avatar_dir / f"{img.hash}.{ext}"
        path.write_bytes(img.data)
        self.avatar_cache[img.hash] = path
        self.avatar_ready.emit(img.hash, path)
        return path

    async def set_avatar_image(self, path: str | Path, mime: str | None = None) -> None:
        path = Path(path)
        data = path.read_bytes()
        if mime is None:
            suffix = path.suffix.lower()
            mime = {
                ".png": "image/png",
                ".gif": "image/gif",
                ".webp": "image/webp",
            }.get(suffix.lower(), "image/jpeg")

        image = {
            "data": data,
            "mimeType": mime,
            "hash": hashlib.sha1(data).hexdigest(),
        }
        await self.rpc_call("ucp.v30.requests.userState.setAvatarImage", image)

    async def clear_avatar_image(self) -> None:
        await self.rpc_call("ucp.v30.requests.userState.setAvatarImageFile", None)

    async def get_username(self) -> str:
        username = await self.rpc_call("ucp.v30.requests.userState.getUserName")
        return username

    async def get_userstate(self, account_id: str | int, *, subscribe_to_user_state: bool = False) -> UserState:
        data = await self.rpc_call("ucp.v30.requests.userState.getUserStatesByAccountId", [account_id,], subscribe_to_user_state)
        return UserState.model_validate(data[0])

    async def get_call_info_for_key(self, kid: str) -> list[CallInfo]:
        res = await self.rpc_call("ucp.v30.requests.functionKey.getCallInfoForKey",kid)
        return [CallInfo.model_validate(item) for item in res] if res else []

    async def get_conference_participants(self, room_id: str) -> list[ConferenceCall]:
        res = await self.rpc_call("ucp.v30.requests.conferencecall.getAllConferenceCallsInRoom", room_id)
        return [ConferenceCall.model_validate(item) for item in res] if res else []

    async def hangup_conference_participant(self, participant_id: str) -> None:
        await self.rpc_call("ucp.v30.requests.conferencecall.hangupCall", participant_id)

    async def mute_conference_participant(self, participant_id: str, mute: bool) -> None:
        await self.rpc_call("ucp.v30.requests.conferencecall.muteToConference", participant_id, mute)

    async def listen_conference_participant(self, participant_id: str, listen: bool) -> None:
        await self.rpc_call("ucp.v30.requests.conferencecall.listenToConference", participant_id, listen)

    async def want_to_talk_conference_participant(self, participant_id: str) -> None:
        await self.rpc_call("ucp.v30.requests.conferencecall.wantToTalkToConference", participant_id)

    async def mute_conference(self, participant_id: str) -> None:
        await self.rpc_call("ucp.v30.requests.conferencecall.onlyOneCanSpeakInRoom", participant_id)

    async def unmute_conference(self, room_id: str) -> None:
        await self.rpc_call("ucp.v30.requests.conferencecall.allCanSpeakInRoom", room_id)

    async def listen_conference(self, room_id: str) -> None:
        await self.rpc_call("ucp.v30.requests.conferencecall.allHearInRoom", room_id)

    async def hangup_conference(self, room_id: str) -> None:
        await self.rpc_call("ucp.v30.requests.conferencecall.quitConference", room_id)

    async def place_call_with_phone(self, number: str, phone_id: str | None = None, call_id: str | None = None) -> str:
        number = (number or "").strip()
        if not number:
            raise ValueError("number required")

        return await self.rpc_call("ucp.v30.requests.call.placeCallWithPhone", number, phone_id, call_id)

    async def accept(self, call_id: str) -> None:
        call_id = (call_id or "").strip()
        if not call_id:
            raise ValueError("call_id required")
        await self.rpc_call("ucp.v30.requests.call.accept", call_id, None)

    async def hangup(self, call_id: str) -> None:
        call_id = (call_id or "").strip()
        if not call_id:
            raise ValueError("call_id required")
        await self.rpc_call("ucp.v30.requests.call.hangupCall", call_id)

    async def search_user_data_by_name(self, search: str) -> list[UserData]:
        search_type = [UserDataSearchType.SearchByName, ]
        res = await self.rpc_call("ucp.v30.requests.account.searchUserData", search, search_type)
        return [UserData.model_validate(item) for item in res] if res else []

    async def search_user_data_by_jabberid(self, search: str) -> list[UserData]:
        search_type = [UserDataSearchType.SearchByJabberId,]
        res = await self.rpc_call("ucp.v30.requests.account.searchUserData", search, search_type)
        return [UserData.model_validate(item) for item in res] if res else []

    async def set_do_not_disturb_setting(self, active: bool) -> None:
        await self.rpc_call("ucp.v30.requests.userState.setDoNotDisturbSetting", active)

    async def set_chat_presence_message(self, text: str) -> None:
        await self.rpc_call("ucp.v30.requests.userState.setChatPresenceMessage", text)

    async def set_primary_phone(self, phone_id: str) -> None:
        await self.rpc_call("ucp.v30.requests.phone.setPrimaryPhoneId", phone_id)

    async def set_group_settings(self, group_id: str, loggedOn: bool):
        group_setting = GroupSetting(id=group_id, loggedOn=loggedOn)
        await self.rpc_call("ucp.v30.requests.group.setGroupSettings", [group_setting.model_dump(exclude_none=True)])

    async def set_redirect_setting(self, setting: RedirectSetting) -> None:
        await self.rpc_call("ucp.v30.requests.redirect.setRedirectSetting", setting.model_dump())

    async def playDtmf(self, call_id: str, digits: str) -> None:
         await self.rpc_call("ucp.v30.requests.call.playDtmf",call_id, digits)

    async def is_sip_phone_in_use(self, soft_phone_id: str) -> bool:
        setting = SoftPhoneSetting(softPhoneId=soft_phone_id)
        return await self.rpc_call("ucp.v30.requests.phone.isSipPhoneInUse", setting.model_dump())

    async def register_sip_phone(self, soft_phone_id: str) -> SoftPhoneConfig:
        setting = SoftPhoneSetting(softPhoneId=soft_phone_id, codecs="alaw, ulaw", natType=SoftPhoneNatType.DEFAULT)
        data = await self.rpc_call("ucp.v30.requests.phone.registerSipPhone", setting.model_dump())
        return SoftPhoneConfig.model_validate(data)

    async def get_available_display_numbers(self) -> list[PhoneNumber]:
        data = await self.rpc_call("ucp.v30.requests.phone.getAvailableDisplayNumbers")
        return [PhoneNumber.model_validate(item) for item in data] if data else []

    async def get_redial_list(self):
        data = await self.rpc_call("ucp.v30.requests.callList.getRedialList",)
        return [CallListEntry.model_validate(item) for item in data]

    async def get_call_list(
            self,
            *,
            kind: CallPresets = CallPresets.ALL,
            period: Period = Period.ALL,
            group_id: str = GroupRestriction.NON_GROUP,
            order_property: str = "startTime",
            order_direction: OrderDirection = OrderDirection.DESCENDING,
            offset: int = 0,
            limit: int = 50,
    ) -> CallList:
        start_before, start_after = self._period_bounds(period)
        direction, result = self._kind_to_restrictions(kind)

        data = await self.rpc_call(
            "ucp.v30.requests.callList.getCallList",
            start_before,
            start_after,
            direction.name or "",
            result.name if result else "",
            group_id,
            order_property or CallListEntryProperties.startTime,
            order_direction,
            offset,
            limit,
        )

        return CallList.model_validate(data)

    def _period_bounds(self, period: Period) -> tuple[datetime | None, datetime | None]:
        now = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        if period == Period.TODAY:
            start = datetime.combine(now.date(), time.min)
            return FAR_FUTURE, start
        if period == Period.DAYS_7:
            return FAR_FUTURE, now - timedelta(days=7)
        if period == Period.DAYS_30:
            return FAR_FUTURE, now - timedelta(days=30)
        # all
        return FAR_FUTURE, EPOCH

    def _kind_to_restrictions(self, kind: CallPresets) -> tuple[CallListEntryDirection, CallListEntryResult | None]:
        if kind == CallPresets.MISSED:
            return CallListEntryDirection.INBOUND, CallListEntryResult.MISSED
        if kind == CallPresets.ANSWERED:
            return CallListEntryDirection.BOTH, CallListEntryResult.ANSWERED
        if kind == CallPresets.INBOUND:
            return CallListEntryDirection.INBOUND, None
        if kind == CallPresets.OUTBOUND:
            return CallListEntryDirection.OUTBOUND, None
        # all
        return CallListEntryDirection.BOTH, None

    def _on_rpc_iq(self, iq: Iq) -> None:
        if iq["type"] != "set":
            return
        # Events nur vom UCI-Dienst der Starface annehmen, nicht von beliebigen XMPP-Teilnehmern
        if iq["from"].bare != self._server_bare_jid:
            self._emit_log("ERROR", f"UCI-Event von fremdem Absender verworfen: {iq['from']}")
            return
        query = iq.xml.find(f"{{{RPC_NS}}}query")
        if query is None:
            return
        method, args = parse_method_call(query)
        arg0 = args[0] if args else None

        if method == "ucp.v30.events.functionKey.receiveFunctionKeyState":
            self._handle_function_key_state(arg0)
        elif method == "ucp.v30.events.functionKey.functionKeysChanged":
            self._handle_function_keys(arg0)
        elif method == "ucp.v30.events.call.receiveCallState":
            self._handle_call_state(arg0)
        elif method == "ucp.v30.events.call.newMessageWaitingIndicationEvent":
            self._handle_new_message_waiting_indication(arg0)
        elif method == "ucp.v30.events.callList.newCallListEntry":
            self._handle_new_call_entry(arg0)
        elif method == "ucp.v30.events.conferencecall.receiveConferenceCallState":
            self._handle_conference_state(arg0)
        elif method == "ucp.v30.events.connection.reset":
            self._handle_connection_reset()
        elif method == "ucp.v30.events.userState.userStateChanged":
            self._handle_user_state(arg0)
        elif method == "ucp.v30.events.phone.phonesChangedEvent":
            self._handle_phones_changed(arg0)
        elif method == "ucp.v30.events.phone.primaryPhoneChangedEvent":
            self._handle_primary_phone_changed(arg0)
        elif method == "ucp.v30.events.phone.newSoftPhoneRegisteredEvent":
            self._handle_soft_phone_registered(arg0)
        elif method == "ucp.v30.events.group.groupSettingsChanged":
            self._handle_group_settings_changed(arg0)
        elif method == "ucp.v30.events.redirect.redirectSettingsChanged":
            self._handle_redirect_settings_changed(arg0)
        else:
            self._emit_log("EVENT", f"{method=} {arg0=}")

        # XEP-0009 Reply
        reply = iq.reply()
        reply["type"] = "result"
        q = ET.Element(f"{{{RPC_NS}}}query")
        mr = ET.SubElement(q, "methodResponse")
        params = ET.SubElement(mr, "params")
        param = ET.SubElement(params, "param")
        param.append(xmlrpc_value(True))
        reply.append(q)
        reply.send()

    def _handle_function_key_state(self, data: Any) -> None:
        key = FunctionKey.model_validate(data)
        h = key.imageHash or key.userState.avatarHash

        if h and not self.get_avatar_path(h):
            async def _fetch_avatar_then_notify(image_hash: str, key: FunctionKey):
                await self.ensure_avatar(image_hash, key_id=key.id)
                self.function_key_state_changed.emit(key)
            asyncio.ensure_future(_fetch_avatar_then_notify(h, key))
        else:
            self.function_key_state_changed.emit(key)

    def _handle_function_keys(self, data: Any) -> None:
        keys = [FunctionKey.model_validate(item) for item in data] if data else []

        todo = []
        for key in keys:
            if key.type != FunctionKeyType.BUSY_LAMP_FIELD:
                continue
            h = key.imageHash or key.userState.avatarHash
            if not h or self.get_avatar_path(h):
                continue
            todo.append((key.id, h, key.name))

        if todo:
            async def _cache_avatars_from_keys(todo):
                self._emit_log("AVATAR", f"loading {len(todo)} images ...")
                for kid, h, name in todo:
                    path = await self.ensure_avatar(h, key_id=kid)
                    if path:
                        self._emit_log("AVATAR", f"{name} -> {h[:12]}")

                self.function_keys_changed.emit(keys)

            asyncio.ensure_future(_cache_avatars_from_keys(todo))
        else:
            self._emit_log("AVATAR", f"Cache is up-to-date ({len(self.avatar_cache)})")
            self.function_keys_changed.emit(keys)

    def _handle_call_state(self, data: Any) -> None:
        call = Call.model_validate(data)
        self.call_state_changed.emit(call)

    def _handle_new_call_entry(self, data: Any) -> None:
        call_list_entry = CallListEntry.model_validate(data)
        self.new_call_entry.emit(call_list_entry)

    def _handle_conference_state(self, data: Any) -> None:
        ccall = ConferenceCall.model_validate(data)
        self.conference_state_changed.emit(ccall)

    def _handle_user_state(self, data: Any, *, itsme: bool = False) -> None:
        ustate = UserState.model_validate(data)
        if itsme:
            self.account_id = ustate.accountId
        if ustate.avatarHash and not self.get_avatar_path(ustate.avatarHash):
            async def _fetch_avatar_then_notify(image_hash: str, ustate: UserState):
                await self.ensure_avatar(image_hash)
                self.user_state_changed.emit(ustate)
            asyncio.ensure_future(_fetch_avatar_then_notify(ustate.avatarHash, ustate))
        else:
            self.user_state_changed.emit(ustate)

    def _handle_phones_changed(self, phones: list[str]) -> None:
        self.phones_changed.emit(phones)

    def _handle_primary_phone_changed(self, phone: str) -> None:
        self.primary_phone_changed.emit(phone)

    def _handle_soft_phone_registered(self, data: Any) -> None:
        srinfo = SoftPhoneRegistrationInfo.model_validate(data)
        self.soft_phone_registered.emit(srinfo)

    def _handle_group_settings_changed(self, data: Any) -> None:
        group_settings = [GroupSetting.model_validate(item) for item in data] if data else []
        self.group_settings_changed.emit(group_settings)

    def _handle_redirect_settings_changed(self, data: Any) -> None:
        redirect_settings = [RedirectSetting.model_validate(item) for item in data] if data else []
        self.redirect_settings_changed.emit(redirect_settings)

    def _handle_new_message_waiting_indication(self, arg0: Any) -> None:
        mwii = MessageWaitingIndicationInfo.model_validate(arg0)
        self._emit_log("NEW_MESSAGE_WAITING", f"a new message is waiting for you: {mwii}")

    def _handle_connection_reset(self) -> None:
        self._emit_error("CONNECTION RESET BY SERVER!")
        self._signals.connection_reset.emit()
        self._ready = False
