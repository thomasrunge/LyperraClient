# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import asyncio
from pathlib import Path
import time

from PySide6 import QtGui
from PySide6.QtCore import Qt, QSize, QTimer, QDateTime, Signal, QObject
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget, QLineEdit, QGraphicsOpacityEffect

from avatartoolbutton import AvatarToolButton
from dialpad import LDialpad
from genericcontainer import GenericContainerWidget
from sipclient import SipClient, SipCall
from uciclient import UciClient
from uci_types import Call, ConferenceCall, CallState, FunctionKeyState
from tones import ToneType
import utils


ICONS = {
    "INCOMING": u":/SF/ring_volume.svg",
    "RINGING": u":/SF/ring_volume.svg",
    "OUTGOING": u":/SF/phone_in_talk.svg",
    "HANGUP": u":/SF/call_end.svg",
    "CONNECTED": u":/SF/phone_in_talk.svg",
    "CONFERENCE_ACTIVE": u":/SF/adaptive_audio_mic.svg",
    "CONFERENCE_INACTIVE": u":/SF/phone_paused.svg",
    "PAUSED": u":/SF/phone_paused.svg",
}

ACTIVE_STATES = (CallState.CONNECTED, CallState.OUTGOING, CallState.RINGBACK, CallState.CONFERENCE_ACTIVE)

TEXTE = {
    "INCOMING": "Eingehender Anruf",
    "RINGING": "Klingelt…",
    "OUTGOING": "Ausgehender Anruf",
    "CONNECTED": "Aktives Gespräch",
    "CONFERENCE_ACTIVE": "Konferenz",
    "CONFERENCE_INACTIVE": "Konferenz (inaktiv)",
    "HANGUP": "Beendet",
}

class _CallManagerSignals(QObject):
    neuer_anruf = Signal(str)
    mute_changed = Signal(bool)
    record_requested = Signal(object, bool)  # SipCall, on/off
    log = Signal(str, str)


class CallManager:

    _PENDING_OUTGOING_TIMEOUT = 15.0

    def __init__(self,
                 audio_dev_out: int,
                 audio_dev_ring: int,
                 ringtonepath: Path,
                 scrollArea_aktive_telefonate: GenericContainerWidget,
                 lineEdit_anruf: QLineEdit,
                 label_anrufer: QLabel,
                 label_angerufener: QLabel,
                 toolButton_hoehrer_abnehmen: QToolButton,
                 toolButton_hoehrer_auflegen: QToolButton,
                 ):
        self._sip_registered = False
        self._audio_dev_out = audio_dev_out
        self._audio_dev_ring = audio_dev_ring
        self._ring_tone_path = ringtonepath
        self._sip_to_sipcallid: dict[str, int] = {}
        self._uci_to_sipcallid: dict[str, str] = {}
        self._sipcallid_to_ucicallid: dict[str, str] = {}
        self._room_to_ucicallid: dict[str, str] = {}
        self._ucicallid_to_room: dict[str, str] = {}
        self._pending_outgoing_sipcalls: list[SipCall] = []
        self._scrollArea_aktive_telefonate = scrollArea_aktive_telefonate
        self._lineEdit_anruf = lineEdit_anruf
        self._label_anrufer = label_anrufer
        self._label_angerufener = label_angerufener
        self._toolButton_hoehrer_abnehmen = toolButton_hoehrer_abnehmen
        self._toolButton_hoehrer_auflegen = toolButton_hoehrer_auflegen
        self._call_states: dict[str, CallState] = {}
        self._call_order: list[str] = []
        self._hold_order: list[str] = []

        self._toolButton_hoehrer_abnehmen.clicked.connect(self.answer_incoming_call)
        self._toolButton_hoehrer_auflegen.clicked.connect(self.hangup_active_call)

        self.signals = _CallManagerSignals()
        self.log = self.signals.log
        self.neuer_anruf = self.signals.neuer_anruf
        self.mute_changed = self.signals.mute_changed
        self.record_requested = self.signals.record_requested

        self._scrollArea_aktive_telefonate.item_selected.connect(self._on_call_selected)

        sip_client = SipClient.instance()
        sip_client.reg_state_changed.connect(self._on_sip_reg_state)
        sip_client.incoming_call.connect(self._on_sip_incoming_call)
        sip_client.call_state_changed.connect(self._on_sip_call_state)
        sip_client.call_media_state_changed.connect(self._on_sip_media_state)
        sip_client.call_hold_changed.connect(self._on_sip_hold_changed)

    def set_audio_dev_out(self, value: int) -> None:
        self._audio_dev_out = value

    def set_audio_dev_ring(self, value: int) -> None:
        self._audio_dev_ring = value

    def set_ring_tone_path(self, value: Path) -> None:
        self._ring_tone_path = value

    def _add_or_update_call(self, call: Call) -> None:
        widget = self._scrollArea_aktive_telefonate.get_widget(call.id)
        if widget is not None:
            widget.update_call_data(call)
        else:
            container = self._scrollArea_aktive_telefonate.widget()
            self.log.emit("CALLFRAME", f"Adding call frame for call ID: {call.id}")
            widget = CallFrameWidget(call, container)
            widget.answer_requested.connect(self._accept_call)
            widget.hangup_requested.connect(self._hangup_call)
            widget.mute_requested.connect(self._mute)
            widget.dialpad_clicked.connect(self._on_dialpad_clicked)
            widget.participant_joined.connect(self._participant_joined)
            widget.participant_left.connect(self._participant_left)
            widget.participant_hangup_requested.connect(self._participant_hangup)
            widget.participant_listening_requested.connect(self._participant_listen)
            widget.participant_mute_requested.connect(self._participant_mute)
            widget.participant_want_to_talk_requested.connect(self._participant_want_to_talk)
            widget.conference_listening_requested.connect(self._conference_listen)
            widget.conference_mute_requested.connect(self._conference_mute)
            widget.conference_hangup_requested.connect(self._conference_hangup)
            widget.record_requested.connect(self._on_record_requested)
            widget.log.connect(self.log)
            self._scrollArea_aktive_telefonate.add_widget(call.id, widget)
            self.neuer_anruf.emit(call.callerName if call.callerName else call.calledNumber)

    def update_call_data(self, call: Call) -> None:
        caller_name = call.callerName or "Unbekannt"
        caller_number = call.callerNumber or "Unbekannt"
        called_name = call.calledName or "Unbekannt"
        called_number = call.calledNumber or "Unbekannt"

        peername = SipClient.instance().peername
        for peer, sip_call_id in zip(call.peerNames or [], call.sipCallIds or []):
            if peername == peer and sip_call_id:
                self._uci_to_sipcallid[call.id] = sip_call_id
                self._sipcallid_to_ucicallid[sip_call_id] = call.id
                break

        if call.state == CallState.HANGUP:
            self._call_states.pop(call.id, None)
            if call.id in self._call_order:
                self._call_order.remove(call.id)
            if call.id in self._hold_order:
                self._hold_order.remove(call.id)
        else:
            self._call_states[call.id] = call.state
            if call.id not in self._call_order:
                self._call_order.append(call.id)
        self._update_hoehrer_buttons()

        state = call.state.value if call.state else "?"
        self.log.emit("CALLSTATE", f"{state}: {caller_name} ({caller_number}) -> {called_name} ({called_number})  (call_id={call.id}, peerNames={call.peerNames}, conferenceRoomId={call.conferenceRoomId}, sipCallIds={call.sipCallIds})")

        match call.state:
            case CallState.INCOMING:
                self._add_or_update_call(call)
            case CallState.OUTGOING:
                if call.id not in self._uci_to_sipcallid:
                    sipcall = self._pop_pending_outgoing_sipcall()
                    if sipcall is not None:
                        try:
                            sip_call_id = sipcall.getInfo().callIdString
                            self._uci_to_sipcallid[call.id] = sip_call_id
                            self._sipcallid_to_ucicallid[sip_call_id] = call.id
                            self.log.emit("SIP", f"mapped outbound SIP call: uci={call.id} <-> sip={sip_call_id}")
                        except Exception as ex:
                            self.log.emit("SIP", f"SIP call mapping failed: {ex}")
                self._add_or_update_call(call)
            case CallState.RINGING:
                self._add_or_update_call(call)
            case CallState.HANGUP:
                if self._sip_registered:
                    SipClient._instance.set_audio_devices(playback_index=self._audio_dev_out)
                    SipClient._instance.play_tone_name(ToneType.ON_HOOK)
                roomid = self._ucicallid_to_room.pop(call.id, None)
                if roomid is not None:
                    self._room_to_ucicallid.pop(roomid, None)
                    self.log.emit("CONFERENCE", f"Room {roomid} closed.")
                sip_call_id = self._uci_to_sipcallid.pop(call.id, None)
                if sip_call_id is not None:
                    self.log.emit("SIPCALL", f"sip_call_id {sip_call_id} ended.")
                    self._sipcallid_to_ucicallid.pop(sip_call_id, None)
                self.log.emit("CALLFRAME", f"Removing call frame for call ID: {call.id}")
                self._scrollArea_aktive_telefonate.remove_widget(call.id)
            case CallState.CONNECTED:
                if self._sip_registered:
                    SipClient._instance.play_tone_name(ToneType.OFF_HOOK)
                    SipClient._instance.set_audio_devices(playback_index=self._audio_dev_out)
                self._add_or_update_call(call)
            case CallState.RINGBACK:  # Freizeichen
                if self._sip_registered:
                    SipClient.instance().play_tone_name(ToneType.RING_BACK)
            case CallState.CONFERENCE_ACTIVE:
                self._room_to_ucicallid[call.conferenceRoomId] = call.id
                self._ucicallid_to_room[call.id] = call.conferenceRoomId
                self.log.emit("CONFERENCE", f"Room {call.conferenceRoomId} entered.")
                self._add_or_update_call(call)
            case CallState.CONFERENCE_INACTIVE:
                self.log.emit("CONFERENCE", f"Room {call.conferenceRoomId} left.")
                self._add_or_update_call(call)

    def _pop_pending_outgoing_sipcall(self) -> SipCall | None:
        now = time.monotonic()
        while self._pending_outgoing_sipcalls:
            sipcall = self._pending_outgoing_sipcalls.pop(0)
            if now - sipcall.created_at > self._PENDING_OUTGOING_TIMEOUT:
                self.log.emit("SIP", f"discarding obsolete outbound SIP call (id={sipcall.getId()})")
                continue
            try:
                sipcall.getInfo()  # checks if call still exists
            except Exception:
                continue
            return sipcall
        return None

    def update_conference_data(self, ccall: ConferenceCall) -> None:
        call_id = self._room_to_ucicallid.get(ccall.roomId, None)
        if call_id is None:
            self.log.emit("CONFERENCE", f"Room {ccall.roomId} for {ccall.id} not found!?")
            return
        widget = self._scrollArea_aktive_telefonate.get_widget(call_id)
        if widget is None:
            self.log.emit("CONFERENCE", f"Widget for room {ccall.roomId} (call_id={call_id}) not found!?")
            return
        widget.update_conference_data(ccall)
        self.log.emit("CONFERENCE", f"{ccall}")

    def call_number(self, number: str):
        number = utils.normalisiere_rufnummer(number)
        self.log.emit("CALL", f"START CALL number={number}")

        asyncio.ensure_future(
            self._start_call_async(number)
        )

    async def _start_call_async(self, nummer: str):
        if not nummer:
            return

        if self._sip_registered:
            self.log.emit("CALL", f"SIP calling {nummer}")
            call = SipClient.instance().place_call(nummer)
            if call is None:
                self.log.emit("CALL", f"SIP call to {nummer} failed")
                return
            ci = call.getInfo()
            self.log.emit("SIP", f"registering outbound call to {ci.remoteUri} (id={ci.id}, callid={ci.callIdString})")
            self._sip_to_sipcallid[ci.callIdString] = ci.id
            self._pending_outgoing_sipcalls.append(call)
        else:
            self.log.emit("CALL", f"UCI calling {nummer}")
            call_id = await UciClient.instance().place_call(nummer)
            self.log.emit("CALL", f"STARTED CALL call_id={call_id}")

    def _update_hoehrer_buttons(self) -> None:
        self._toolButton_hoehrer_abnehmen.setEnabled(self._incoming_call_id() is not None)
        self._toolButton_hoehrer_auflegen.setEnabled(len(self._call_states) > 0)

    def _incoming_call_id(self) -> str | None:
        for call_id in reversed(self._call_order):
            if self._call_states.get(call_id) in (CallState.INCOMING, CallState.RINGING):
                return call_id
        return None

    def _active_call_id(self) -> str | None:
        sipcall = SipClient.instance().active_call if self._sip_registered else None
        if sipcall is not None:
            try:
                call_id = self._sipcallid_to_ucicallid.get(sipcall.getInfo().callIdString)
            except Exception:
                call_id = None
            if call_id in self._call_states:
                return call_id

        selected = self._scrollArea_aktive_telefonate.get_selected_id()
        if selected and self._call_states.get(selected) in ACTIVE_STATES and selected not in self._hold_order:
            return selected

        for call_id in reversed(self._call_order):
            if call_id in self._hold_order:
                continue
            if self._call_states.get(call_id) in ACTIVE_STATES:
                return call_id
        return None

    def has_incoming_call(self) -> bool:
        return self._incoming_call_id() is not None

    def answer_incoming_call(self) -> None:
        call_id = self._incoming_call_id()
        if call_id is None:
            self.log.emit("CALL", "ANSWER: no incoming call")
            return

        active_call_id = self._active_call_id()
        if active_call_id is not None and active_call_id != call_id:
            self._hold_call(active_call_id)

        self._accept_call(call_id)
        self._scrollArea_aktive_telefonate.set_selected(call_id)

    def hangup_active_call(self) -> None:
        call_id = self._active_call_id()
        if call_id is None:
            call_id = self._incoming_call_id()
        if call_id is None:
            self.log.emit("CALL", "HANGUP: no call to hang up")
            return

        self._hangup_call(call_id)
        self._resume_latest_held_call(exclude=call_id)

    def reject_incoming_call(self) -> bool:
        call_id = self._incoming_call_id()
        if call_id is None:
            self.log.emit("CALL", f"REJECT: no incoming call (states={dict(self._call_states)})")
            return False
        self.log.emit("CALL", f"REJECT CALL call_id={call_id} (UCI)")
        asyncio.ensure_future(UciClient.instance().hangup(call_id))
        return True

    def toggle_mute_active_call(self) -> None:
        call_id = self._active_call_id()
        if call_id is None:
            return
        w = self._scrollArea_aktive_telefonate.get_widget(call_id)
        if w is None:
            return
        w.toggle_mute()  # betätigt die eigene Mikrofon-Taste, das löst das Stummschalten aus

    def _get_sipcall(self, call_id: str) -> SipCall | None:
        sip_call_id = self._uci_to_sipcallid.get(call_id)
        s_id = self._sip_to_sipcallid.get(sip_call_id) if sip_call_id is not None else None
        if s_id is None or SipClient._instance is None:
            return None
        return SipClient._instance.get_call(s_id)

    def _hold_call(self, call_id: str) -> None:
        sipcall = self._get_sipcall(call_id)
        if sipcall is None:
            self.log.emit("CALL", f"HOLD not possible for call_id={call_id}")
            return
        SipClient.instance().hold_call(sipcall)
        self.log.emit("CALL", f"HOLD {call_id}")

    def _resume_latest_held_call(self, exclude: str | None = None) -> str | None:
        for call_id in reversed(self._hold_order):
            if call_id == exclude:
                continue
            sipcall = self._get_sipcall(call_id)
            if sipcall is None:
                continue
            SipClient.instance().resume_call(sipcall)
            self._scrollArea_aktive_telefonate.set_selected(call_id)
            self.log.emit("CALL", f"RESUME {call_id}")
            return call_id
        return None

    def _accept_call(self, call_id: str):
        self.log.emit("CALL", f"ACCEPT CALL call_id={call_id}")

        if self._sip_registered:
            sipcall = self._get_sipcall(call_id)
            if sipcall:
                try:
                    sipcall.accept_call()
                except Exception as ex:
                    self.log.emit("CALL", f"ACCEPT FAILED call_id={call_id}: {ex}")
            else:
                self.log.emit("CALL", f"CALL NOT FOUND call_id={call_id}")
        else:
            asyncio.ensure_future(UciClient.instance().accept(call_id))
        self.log.emit("CALL", f"ACCEPT {call_id}")

    def _hangup_call(self, call_id: str):
        self.log.emit("CALL", f"HANGUP CALL call_id={call_id}")

        sipcall = self._get_sipcall(call_id) if self._sip_registered else None
        if sipcall is not None:
            self.log.emit("CALL", f" that's SIP call {sipcall.getId()}")
            sipcall.safe_hangup()
        else:
            if self._sip_registered:
                self.log.emit("CALL", f"CALL NOT FOUND call_id={call_id}, trying UCI.")
            asyncio.ensure_future(UciClient.instance().hangup(call_id))
        self.log.emit("CALL", f"HANGUP {call_id}")

    def _mute(self, call_id: str, mute: bool):
        self.log.emit("CALL", f"MUTE CALL call_id={call_id} muted={mute}")

        if self._sip_registered:
            sipcall = self._get_sipcall(call_id)
            if sipcall is not None:
                self.log.emit("CALL", f" that's SIP call {sipcall.getId()}")
                sipcall.set_muted(mute)
            else:
                self.log.emit("CALL", f"CALL NOT FOUND call_id={call_id}")
        self.mute_changed.emit(mute)

    def _on_dialpad_clicked(self, call_id: str, digits: str):
        self.log.emit("CALL", f"DIALPAD CLICKED: {call_id} {digits}")
        sipcall = self._get_sipcall(call_id)
        if sipcall:
            sipcall.send_dtmf(digits)
            self.log.emit("CALL", f"  SIP DTMF {digits}")
        else:
            asyncio.ensure_future(UciClient.instance().playDtmf(call_id, digits))
            self.log.emit("CALL", f"  UCI DTMF {digits}")

    def _participant_joined(self, call_name: str):
        self.log.emit("CONFERENCE", f"PARTICIPANT JOINED: {call_name}")
        sc = SipClient.instance()
        if not sc.is_playing:
            sc.play_tone_name(ToneType.CONFERENCE_JOIN)

    def _participant_left(self, call_name: str):
        self.log.emit("CONFERENCE", f"PARTICIPANT LEFT: {call_name}")
        sc = SipClient.instance()
        if not sc.is_playing:
            sc.instance().play_tone_name(ToneType.CONFERENCE_LEAVE)

    def _participant_hangup(self, call_id: str, participant_id: str):
        self.log.emit("CONFERENCE", f"PARTICIPANT HANGUP: {participant_id} on {call_id}")
        async def _hangup_conference(participant_id: str):
            await UciClient.instance().hangup_conference_participant(participant_id)
        asyncio.ensure_future(_hangup_conference(participant_id))

    def _participant_listen(self, call_id: str, participant_id: str, listen: bool):
        self.log.emit("CONFERENCE", f"CONFERENCE {"LISTEN" if listen else "UNLISTEN"}: {participant_id} on {call_id}")
        async def _listen_conference(participant_id: str, listen: bool):
            await UciClient.instance().listen_conference_participant(participant_id, listen)
        asyncio.ensure_future(_listen_conference(participant_id, listen))

    def _participant_mute(self, call_id: str, participant_id: str, muted: bool):
        self.log.emit("CONFERENCE", f"PARTICIPANT {"MUTE" if muted else "UNMUTE"}: {participant_id} on {call_id}")
        async def _mute_to_conference(participant_id: str, muted: bool):
            await UciClient.instance().mute_conference_participant(participant_id, muted)
        asyncio.ensure_future(_mute_to_conference(participant_id, muted))

    def _participant_want_to_talk(self, call_id: str, participant_id: str):
        self.log.emit("CONFERENCE", f"PARTICIPANT WANT TO TALK: {participant_id} on {call_id}")
        async def _want_to_talk_conference(participant_id: str):
            await UciClient.instance().want_to_talk_conference_participant(participant_id)
        asyncio.ensure_future(_want_to_talk_conference(participant_id))

    def _conference_listen(self, room_id: str):
        self.log.emit("CONFERENCE", f"CONFERENCE LISTEN: {room_id}")
        async def _listen_conference():
            await UciClient.instance().listen_conference(room_id)
        asyncio.ensure_future(_listen_conference())

    def _conference_mute(self, room_id: str, participant_id: str, muted: bool):
        self.log.emit("CONFERENCE", f"CONFERENCE {"MUTE" if muted else "UNMUTE"}: {participant_id} in room {room_id}")
        async def _mute_conference(participant_id: str):
            await UciClient.instance().mute_conference(participant_id)
        async def _unmute_conference(room_id: str):
            await UciClient.instance().unmute_conference(room_id)
        if muted:
            asyncio.ensure_future(_mute_conference(participant_id))
        else:
            asyncio.ensure_future(_unmute_conference(room_id))

    def _conference_hangup(self, room_id: str):
        self.log.emit("CONFERENCE", f"HANGUP Room {room_id}")
        async def _hangup_conference():
            await UciClient.instance().hangup_conference(room_id)
        asyncio.ensure_future(_hangup_conference())

    def _on_record_requested(self, call_id: str, checked: bool = False):
        self.log.emit("CALL", f"Recording call {call_id} {"START" if checked else "STOP"}")
        sipcall = self._get_sipcall(call_id)
        if sipcall is None:
            self.log.emit("CALL", f"Recording not possible for call_id={call_id}")
            return
        self.record_requested.emit(sipcall, checked)

    def _on_call_selected(self, call_id: str, w: "CallFrameWidget"):
        self.log.emit("CALL", f"SWITCH call_id={call_id}")
        sipcall = self._get_sipcall(call_id)
        if sipcall is None:
            self.log.emit("CALL", f"FAILED TO SWITCH TO CALL {call_id}: no SIP call")
            return
        self.log.emit("CALL", f" that's SIP call {sipcall.getId()}")
        try:
            SipClient.instance().switch_call(sipcall)
            self.log.emit("CALL SWITCH", f"CALL SELECTED: {call_id}")
        except Exception as ex:
            self.log.emit("CALL", f"FAILED TO SWITCH TO CALL {call_id}: {ex}")

    def _on_sip_incoming_call(self, call):
        ci = call.getInfo()
        self.log.emit("SIP", f"registering inbound call from {ci.remoteUri} (id={ci.id}, callid={ci.callIdString})")
        self._sip_to_sipcallid[ci.callIdString] = ci.id

    def _on_sip_call_state(self, call, state_text: str):
        cid = call.getId()
        self.log.emit("SIP", f"call state for {cid}: {state_text}")
        match state_text:
            case "INCOMING":
                if self._ring_tone_path:
                    SipClient.instance().set_audio_devices(playback_index=self._audio_dev_ring)
                    SipClient.instance().play_tone(self._ring_tone_path, loop=True)
            case "DISCONNECTED":
                sc = SipClient.instance()
                if sc.is_playing:
                    sc.stop_tone()
                for callidstring, callid in self._sip_to_sipcallid.items():
                    if callid == cid:
                        self.log.emit("SIP", f"removing active call id={callid}, callid={callidstring}")
                        del self._sip_to_sipcallid[callidstring]
                        break
                self._pending_outgoing_sipcalls = [
                    c for c in self._pending_outgoing_sipcalls if c.getId() != cid
                ]
            case "CALLING":
                # ausgehender Anruf
                pass

    def _on_sip_reg_state(self, active: bool, status: str):
        self._sip_registered = active
        self.log.emit("SIP", f"Registration {'active' if active else 'inactive'}: {status}")

    def _on_sip_media_state(self, call, active: bool):
        self.log.emit("SIP", f"Media {'active' if active else 'inactive'} for call {call.getId()}")

    def _on_sip_hold_changed(self, call, held: bool):
        try:
            self.log.emit("SIP", f"HOLD CHANGED call_id={call.getId()} - {'HOLD' if held else 'ACTIVE'}")
            sip_call_id = call.getInfo().callIdString
            uci_call_id = self._sipcallid_to_ucicallid.get(sip_call_id)
            if uci_call_id is not None:
                if uci_call_id in self._hold_order:
                    self._hold_order.remove(uci_call_id)
                if held:
                    self._hold_order.append(uci_call_id)
            widget = self._scrollArea_aktive_telefonate.get_widget(uci_call_id)
            widget.set_hold(held)
        except Exception as ex:
            self.log.emit("SIP", f"HOLD CHANGED ERROR: {ex}")
        self._update_hoehrer_buttons()

class CallWidget(QWidget):
    hangup_requested = Signal()
    answer_requested = Signal()
    mute_requested = Signal(bool)
    dialpad_clicked = Signal(str)
    record_requested = Signal(bool)
    log = Signal(str, str)

    def __init__(self, data: Call, parent: QWidget | None = None):
        super().__init__(parent)
        self.ldialpad = None
        self._setup_ui()
        self.update_call_data(data)

    def _setup_ui(self):
        self.horizontalLayout = QHBoxLayout()

        self.toolButton_anrufer = AvatarToolButton()
        self.toolButton_anrufer.setIconSize(QSize(64, 64))
        self.horizontalLayout.addWidget(self.toolButton_anrufer)

        self.label_anrufername = QLabel()
        self.label_anrufernummer = QLabel()
        self.line = QFrame()
        self.line.setFrameShape(QFrame.Shape.HLine)
        self.line.setFrameShadow(QFrame.Shadow.Sunken)
        self.label_extra = QLabel()

        self.verticalLayout = QVBoxLayout()
        self.verticalLayout.addWidget(self.label_anrufername)
        self.verticalLayout.addWidget(self.label_anrufernummer)
        self.verticalLayout.addWidget(self.line)
        self.verticalLayout.addWidget(self.label_extra)
        self.horizontalLayout.addLayout(self.verticalLayout)

        self.toolButton_keyboard = QToolButton()
        self.toolButton_keyboard.setIcon(QIcon(u":/SF/keyboard.svg"))
        self.toolButton_keyboard.setIconSize(QSize(25, 25))
        self.toolButton_keyboard.clicked.connect(self._on_keyboard_clicked)

        self.toolButton_mic = QToolButton()
        self.toolButton_mic.setIcon(QIcon(u":/SF/mic.svg"))
        self.toolButton_mic.setIconSize(QSize(25, 25))
        self.toolButton_mic.setCheckable(True)
        self.toolButton_mic.toggled.connect(self._on_mute_clicked)

        self.toolButton_record = QToolButton()
        icon_record = QIcon()
        icon_record.addFile(":/SF/record_start.svg", state=QIcon.State.On)
        icon_record.addFile(":/SF/stop_circle.svg", state=QIcon.State.Off)
        self.toolButton_record.setIcon(icon_record)
        self.toolButton_record.setIconSize(QSize(25, 25))
        self.toolButton_record.setCheckable(True)
        self.toolButton_record.setChecked(False)
        self.toolButton_record.clicked.connect(self._on_record_clicked)

        self.toolButton_hangup = QToolButton()
        self.toolButton_hangup.setIcon(QIcon(u":/SF/call_end.svg"))
        self.toolButton_hangup.setIconSize(QSize(48, 48))
        self.toolButton_hangup.clicked.connect(self._on_hangup_clicked)

        self.toolButton_answer = QToolButton()
        self.toolButton_answer.setIcon(QIcon(u":/SF/call_green.svg"))
        self.toolButton_answer.setIconSize(QSize(48, 48))
        self.toolButton_answer.clicked.connect(self._on_answer_clicked)

        button_layout = QHBoxLayout()
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setSpacing(6)

        button_layout.addWidget(self.toolButton_keyboard, alignment=Qt.AlignmentFlag.AlignBottom)
        button_layout.addWidget(self.toolButton_mic, alignment=Qt.AlignmentFlag.AlignBottom)
        button_layout.addWidget(self.toolButton_record, alignment=Qt.AlignmentFlag.AlignBottom)
        button_layout.addWidget(self.toolButton_hangup, alignment=Qt.AlignmentFlag.AlignBottom)
        button_layout.addWidget(self.toolButton_answer, alignment=Qt.AlignmentFlag.AlignBottom)

        self.horizontalLayout.addLayout(button_layout)

        self.horizontalLayout.setStretch(1, 1)
        self.setLayout(self.horizontalLayout)

    def update_call_data(self, call: Call):
        self.label_anrufername.setText(call.callerName if call.callerName else "Unbekannt")
        self.label_anrufernummer.setText(call.callerNumber if call.callerNumber else "Unbekannt")
        extra: list[str] = []
        if call.calledName:
            extra.append(f"→ {call.calledName} ({call.calledNumber})")
        if call.conferenceRoomId:
            extra.append(f"Konferenz {call.conferenceRoomId}")
        if call.groupId:
            extra.append(f"Gruppe {call.groupId}")
        self.label_extra.setText(", ".join(extra))

        self.set_answer_visible(call.state in (CallState.INCOMING, CallState.RINGING))

        if call.avatarHash:
            px = UciClient.instance().get_avatar_path(call.avatarHash)
            if px:
                self.toolButton_anrufer.set_avatar_pixmap(QPixmap(str(px)))
        else:
            if call.accountId:
                async def _fetch_userdata_and_update_avatar(account_id: str):
                    userstate = await UciClient.instance().get_userstate(account_id)
                    if userstate.avatarHash:
                        px = await UciClient.instance().ensure_avatar(userstate.avatarHash)
                        if px:
                            self.toolButton_anrufer.set_avatar_pixmap(QPixmap(str(px)))
                asyncio.ensure_future(_fetch_userdata_and_update_avatar(call.accountId))

    def _on_keyboard_clicked(self, checked: bool = False):
        self.log.emit("CALLWIDGET", f"DIALPAD: {checked}")
        if self.ldialpad is None:
            self.ldialpad = LDialpad(self)
            self.ldialpad.button_clicked.connect(self.dialpad_clicked)
        pos = self.toolButton_keyboard.mapToGlobal(self.toolButton_keyboard.rect().bottomLeft())
        self.ldialpad.move(pos)
        self.ldialpad.show()

    def _on_record_clicked(self, checked: bool = False):
        self.log.emit("CALLWIDGET", f"RECORD: {checked}")
        self.record_requested.emit(checked)

    def _on_mute_clicked(self, checked: bool):
        self.log.emit("CALLWIDGET", f"MUTE: {checked}")
        self.mute_requested.emit(checked)

    def _on_hangup_clicked(self):
        self.log.emit("CALLWIDGET", "HANGUP CLICKED")
        self.hangup_requested.emit()

    def _on_answer_clicked(self):
        self.log.emit("CALLWIDGET", "ANSWER CLICKED")
        self.set_answer_visible(False)
        self.answer_requested.emit()

    def set_answer_visible(self, visible: bool):
        self.toolButton_answer.setVisible(visible)


class ConferenceParticipantWidget(QWidget):
    listening_clicked = Signal(str, bool)
    mute_clicked = Signal(str, bool)
    want_to_talk_clicked = Signal(str)
    participant_hangup_clicked = Signal(str)
    conference_listening_clicked = Signal(bool)
    conference_mute_clicked = Signal(bool)
    conference_hangup_clicked = Signal()
    record_requested = Signal(bool)

    log = Signal(str, str)

    def __init__(self,
                 parent: QWidget,
                 ccall: ConferenceCall,
                 is_self: bool = False,
                 ):
        super().__init__(parent)
        self.ccall = ConferenceCall()
        self.is_self = is_self
        self._setup_ui(ccall.admin)
        self.update_conference_data(ccall)

    def _setup_ui(self, is_admin: bool):
        self.horizontalLayout = QHBoxLayout()

        self.toolButton_anrufer = AvatarToolButton()
        self.toolButton_anrufer.setIconSize(QSize(64, 64))
        self.toolButton_anrufer.set_function_key_state(FunctionKeyState.UNAVAILABLE)
        self.horizontalLayout.addWidget(self.toolButton_anrufer)

        self.label_anrufername = QLabel()
        self.label_anrufernummer = QLabel()
        self.line = QFrame()
        self.line.setFrameShape(QFrame.Shape.HLine)
        self.line.setFrameShadow(QFrame.Shadow.Sunken)
        self.label_extra = QLabel()

        self.verticalLayout = QVBoxLayout()
        self.verticalLayout.addWidget(self.label_anrufername)
        self.verticalLayout.addWidget(self.label_anrufernummer)
        self.verticalLayout.addWidget(self.line)
        self.verticalLayout.addWidget(self.label_extra)
        self.horizontalLayout.addLayout(self.verticalLayout)

        button_layout = QHBoxLayout()
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setSpacing(6)

        if is_admin:
            self.label_admin = QLabel()
            self.label_admin.setPixmap(QPixmap(u":/SF/crown.svg").scaled(25, 25))
            button_layout.addWidget(self.label_admin, alignment=Qt.AlignmentFlag.AlignBottom)

        if self.is_self:
            self.toolButton_record = QToolButton()
            icon_record = QIcon()
            icon_record.addFile(":/SF/record_start.svg", state=QIcon.State.On)
            icon_record.addFile(":/SF/stop_circle.svg", state=QIcon.State.Off)
            self.toolButton_record.setIcon(icon_record)
            self.toolButton_record.setIconSize(QSize(25, 25))
            self.toolButton_record.setCheckable(True)
            self.toolButton_record.setChecked(False)
            self.toolButton_record.clicked.connect(self._on_record_requested)
            button_layout.addWidget(self.toolButton_record, alignment=Qt.AlignmentFlag.AlignBottom)

        icon_hearing = QIcon()
        icon_hearing.addFile(":/SF/hearing.svg", state=QIcon.State.On)
        icon_hearing.addFile(":/SF/hearing_disabled.svg", state=QIcon.State.Off)
        self.toolButton_listening = QToolButton()
        self.toolButton_listening.setIcon(icon_hearing)
        self.toolButton_listening.setIconSize(QSize(25, 25))
        self.toolButton_listening.setCheckable(True)
        self.toolButton_listening.setChecked(True)
        self.toolButton_listening.setEnabled(True)
        self.toolButton_listening.clicked.connect(self._on_listening_clicked)
        button_layout.addWidget(self.toolButton_listening, alignment=Qt.AlignmentFlag.AlignBottom)

        icon_listening = QIcon()
        icon_listening.addFile(":/SF/mic.svg", state=QIcon.State.On)
        icon_listening.addFile(":/SF/mic_off.svg", state=QIcon.State.Off)
        self.toolButton_mic = QToolButton()
        self.toolButton_mic.setIcon(icon_listening)
        self.toolButton_mic.setIconSize(QSize(25, 25))
        self.toolButton_mic.setCheckable(True)
        self.toolButton_mic.setChecked(True)
        self.toolButton_mic.setEnabled(True)
        self.toolButton_mic.clicked.connect(self._on_mute_clicked)
        button_layout.addWidget(self.toolButton_mic, alignment=Qt.AlignmentFlag.AlignBottom)

        self.toolButton_want_to_talk = QToolButton()
        self.toolButton_want_to_talk.setIcon(QIcon(u":/SF/waving_hand.svg"))
        self.toolButton_want_to_talk.setIconSize(QSize(25, 25))
        self.toolButton_want_to_talk.setCheckable(True)
        self.toolButton_want_to_talk.setEnabled(self.is_self)
        self.toolButton_want_to_talk.setVisible(False)
        self.toolButton_want_to_talk.clicked.connect(self._on_want_to_talk_clicked)
        button_layout.addWidget(self.toolButton_want_to_talk, alignment=Qt.AlignmentFlag.AlignBottom)

        if self.is_self and is_admin:
            self.line_2 = QFrame()
            self.line_2.setFrameShape(QFrame.Shape.VLine)
            self.line_2.setFrameShadow(QFrame.Shadow.Sunken)
            self.line_2.setLineWidth(10)

            self.toolButton_listening_conf = QToolButton()
            self.toolButton_listening_conf.setIcon(icon_hearing)
            self.toolButton_listening_conf.setIconSize(QSize(25, 25))
            self.toolButton_listening_conf.setCheckable(True)
            self.toolButton_listening_conf.setChecked(True)
            self.toolButton_listening_conf.clicked.connect(self._on_listening_conf_clicked)
            button_layout.addWidget(self.toolButton_listening_conf, alignment=Qt.AlignmentFlag.AlignBottom)

            self.toolButton_mic_conf = QToolButton()
            self.toolButton_mic_conf.setIcon(icon_listening)
            self.toolButton_mic_conf.setIconSize(QSize(25, 25))
            self.toolButton_mic_conf.setCheckable(True)
            self.toolButton_mic_conf.setChecked(True)
            self.toolButton_mic_conf.clicked.connect(self._on_mute_conf_clicked)
            button_layout.addWidget(self.toolButton_mic_conf, alignment=Qt.AlignmentFlag.AlignBottom)

        if self.is_self or is_admin:
            self.toolButton_hangup = QToolButton()
            self.toolButton_hangup.setIcon(QIcon(u":/SF/call_end.svg"))
            self.toolButton_hangup.setIconSize(QSize(36, 36))
            self.toolButton_hangup.clicked.connect(self._on_participant_hangup_clicked)
            button_layout.addWidget(self.toolButton_hangup, alignment=Qt.AlignmentFlag.AlignBottom)

        if self.is_self and is_admin:
            self.toolButton_end_conference = QToolButton()
            self.toolButton_end_conference.setIcon(QIcon(u":/SF/adaptive_audio_mic_off.svg"))
            self.toolButton_end_conference.setIconSize(QSize(48, 48))
            self.toolButton_end_conference.clicked.connect(self._on_conference_hangup_clicked)
            button_layout.addWidget(self.toolButton_end_conference, alignment=Qt.AlignmentFlag.AlignBottom)

        self.horizontalLayout.addLayout(button_layout)

        self.horizontalLayout.setStretch(1, 1)
        self.setLayout(self.horizontalLayout)

    def update_conference_data(self, ccall: ConferenceCall):
        self.log.emit("CONF_UPDATE", f"{ccall}")
        self.ccall.id = ccall.id
        if self.ccall.name != ccall.name:
            self.ccall.name = ccall.name
            self.label_anrufername.setText(self.ccall.name)
        if self.ccall.number != ccall.number:
            self.ccall.number = ccall.number
            self.label_anrufernummer.setText(self.ccall.number)
        if self.ccall.enteredTimestamp != ccall.enteredTimestamp:
            self.ccall.enteredTimestamp = ccall.enteredTimestamp
            self.label_extra.setText(f"↳ {ccall.enteredTimestamp.strftime('%H:%M:%S')}")
        if self.ccall.avatarHash != ccall.avatarHash:
            self.ccall.avatarHash = ccall.avatarHash
            async def _fetch_avatar_and_update(avatarhash: str):
                px = await UciClient.instance().ensure_avatar(avatarhash)
                if px:
                    self.toolButton_anrufer.set_avatar_pixmap(QPixmap(str(px)))
                else:
                    self.toolButton_anrufer.set_avatar_pixmap(None)
            asyncio.ensure_future(_fetch_avatar_and_update(self.ccall.avatarHash))
        if self.ccall.talking != ccall.talking:
            self.ccall.talking = ccall.talking
            self.toolButton_anrufer.set_function_key_state(FunctionKeyState.INACTIVE if self.ccall.talking else FunctionKeyState.UNAVAILABLE)
        if self.ccall.listening != ccall.listening:
            self.ccall.listening = ccall.listening
            self.toolButton_listening.setChecked(self.ccall.listening)
        if self.ccall.muted != ccall.muted:
            self.ccall.muted = ccall.muted
            self.toolButton_mic.setChecked(False == self.ccall.muted)
        if self.ccall.wantToSpeak != ccall.wantToSpeak:
            self.ccall.wantToSpeak = ccall.wantToSpeak
            self.toolButton_want_to_talk.setVisible(self.ccall.muted)
            self.toolButton_want_to_talk.setChecked(self.ccall.wantToSpeak != 0)

    def _on_record_requested(self, checked: bool = False):
        self.record_requested.emit(checked)

    def _on_listening_clicked(self):
        self.listening_clicked.emit(self.ccall.id, self.toolButton_listening.isChecked())

    def _on_mute_clicked(self):
        self.mute_clicked.emit(self.ccall.id, False == self.toolButton_mic.isChecked())

    def _on_listening_conf_clicked(self):
        self.conference_listening_clicked.emit(self.toolButton_listening_conf.isChecked())

    def _on_mute_conf_clicked(self):
        self.conference_mute_clicked.emit(False == self.toolButton_mic_conf.isChecked())

    def _on_want_to_talk_clicked(self):
        self.want_to_talk_clicked.emit(self.ccall.id)

    def _on_participant_hangup_clicked(self):
        self.participant_hangup_clicked.emit(self.ccall.id)

    def _on_conference_hangup_clicked(self):
        self.conference_hangup_clicked.emit()


class CallFrameWidget(QWidget):
    answer_requested = Signal(str)
    hangup_requested = Signal(str)
    mute_requested = Signal(str, bool)
    dialpad_clicked = Signal(str, str)
    participant_joined = Signal(str)
    participant_left = Signal(str)
    participant_hangup_requested = Signal(str, str)
    participant_listening_requested = Signal(str, str, bool)
    participant_mute_requested = Signal(str, str, bool)
    participant_want_to_talk_requested = Signal(str, str)
    conference_listening_requested = Signal(str, bool)
    conference_mute_requested = Signal(str, str, bool)
    conference_hangup_requested = Signal(str)
    record_requested = Signal(str, bool)
    log = Signal(str, str)

    def __init__(self, call: Call, parent: QWidget | None = None):
        super().__init__(parent)
        self.call_id = call.id
        self.room_id = None
        self.account_id = UciClient.instance().account_id
        self.is_conference = False
        self.is_recording = False
        self.me: CallWidget | None = None
        self.participants: dict[str, ConferenceParticipantWidget] = {}

        self._setup_ui()
        self.update_call_data(call)

        duration = int(call.duration) if call.duration else 0
        self._start_time = QDateTime.currentDateTime().addSecs(-max(0, duration))
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._update_dauer_label)
        self._timer.start()
        self._update_dauer_label()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 6, 8, 6)
        root.setSpacing(6)

        header = QHBoxLayout()
        self.label_anruficon = QLabel()
        self.label_anruftext = QLabel()
        self.label_dauer_anruf = QLabel()
        font = self.label_dauer_anruf.font()
        font.setStyleHint(QtGui.QFont.StyleHint.Monospace)
        self.label_dauer_anruf.setFont(font)
        self.label_dauer_anruf.setStyleSheet("color: #666;")

        header.addWidget(self.label_anruficon)
        header.addWidget(self.label_anruftext, 1)
        header.addWidget(self.label_dauer_anruf)
        root.addLayout(header)

        self.teilnehmer_layout = QVBoxLayout()
        self.teilnehmer_layout.setSpacing(8)
        root.addLayout(self.teilnehmer_layout)

    def set_hold(self, held: bool) -> None:
        self.log.emit("ACTIVECALL", f"HOLD: {self.call_id} - {held}")
        icon_path = ICONS.get("PAUSED") if held else ICONS.get("CONNECTED")
        self.label_anruficon.setPixmap(QPixmap(icon_path).scaled(16, 16))
        self.label_anruftext.setText("Gehalten" if held else "Anruf")
        if not hasattr(self, "_opacity_effect"):
            self._opacity_effect = QGraphicsOpacityEffect(self)
            self.setGraphicsEffect(self._opacity_effect)
        self._opacity_effect.setOpacity(0.55 if held else 1.0)

    def toggle_mute(self):
        if self.me:
            self.me.toolButton_mic.toggle()
        elif self.is_conference:
            for p_w in self.participants.values():
                if p_w.is_self:
                    p_w.toolButton_mic.click()  # hängt an clicked, toggle() würde nur das Symbol ändern
                    break

    def update_call_data(self, call: Call):
        icon_path = ICONS.get(call.state, ICONS["CONNECTED"])
        self.label_anruficon.setPixmap(QPixmap(icon_path).scaled(16, 16))

        anruftext = TEXTE.get(call.state, "Anruf")
        self.label_anruftext.setText(anruftext)

        if call.state == CallState.CONFERENCE_ACTIVE:
            self.is_conference = True
            self.room_id = call.conferenceRoomId
            self.label_anruftext.setText(f"{anruftext} {call.conferenceRoomId}")
            self.log.emit("CONFERENCE", f"CALL ID: {call.id}, ROOM ID: {call.conferenceRoomId}")
            async def _fetch_and_process(conf_room_id: str):
                ccalllist: list[ConferenceCall] = await UciClient.instance().get_conference_participants(conf_room_id)
                participants_remain: list[str] = []
                participants_new: list[str] = []
                participants_vanished = list(self.participants.keys())

                self.log.emit("CONFERENCE", f"ACTIVE participants: {len(ccalllist)}")
                for num, ccall in enumerate(ccalllist):
                    self.log.emit("CONFERENCE", f" participant {num}: {ccall.name} ({ccall.number}) - account={ccall.accountId}, ccall_id={ccall.id}")

                    if ccall.id not in self.participants:
                        participants_new.append(ccall.id)
                    else:
                        participants_vanished.remove(ccall.id)
                        participants_remain.append(ccall.id)

                if self.me:
                    self.teilnehmer_layout.removeWidget(self.me)
                    self.me.answer_requested.disconnect()
                    self.me.hangup_requested.disconnect()
                    self.me.mute_requested.disconnect()
                    self.me.dialpad_clicked.disconnect()
                    self.me.record_requested.disconnect()
                    self.me.log.disconnect()
                    self.me.deleteLater()
                    self.me = None

                for ccall in ccalllist:
                    if ccall.id in participants_remain:
                        self.update_conference_data(ccall)

                for ccall in ccalllist:
                    if ccall.id in participants_vanished:
                        ccall.state = CallState.HANGUP
                        self.update_conference_data(ccall)

                for ccall in ccalllist:
                    if ccall.id in participants_new:
                        self._add_conference_participant(ccall)
                        self.participant_joined.emit(ccall.name)

            asyncio.ensure_future(_fetch_and_process(call.conferenceRoomId))

        if not self.is_conference:
            if self.me:
                self.me.update_call_data(call)
            else:
                self.me = CallWidget(call)
                self.me.answer_requested.connect(self._on_answer_requested)
                self.me.hangup_requested.connect(self._on_hangup_requested)
                self.me.mute_requested.connect(self._on_mute_requested)
                self.me.dialpad_clicked.connect(self._on_dialpad_clicked)
                self.me.record_requested.connect(self._on_record_requested)
                self.me.log.connect(self.log)
                self.teilnehmer_layout.addWidget(self.me)

    def update_conference_data(self, ccall: ConferenceCall):
        if len(self.participants) > 0 and ccall.id not in self.participants:
            # someone came late, add it
            self._add_conference_participant(ccall)

        w = self.participants.get(ccall.id)
        if w is None:
            return
        if ccall.state == CallState.HANGUP:
            self.log.emit("ACTIVECALLWIDGET", f"removing conference participant: {ccall.id} - {ccall.name}{' (ADMIN)' if ccall.admin else ''}")
            w = self.participants[ccall.id]
            self.teilnehmer_layout.removeWidget(w)
            w.listening_clicked.disconnect()
            w.mute_clicked.disconnect()
            w.want_to_talk_clicked.disconnect()
            w.participant_hangup_clicked.disconnect()
            w.conference_listening_clicked.disconnect()
            w.conference_mute_clicked.disconnect()
            w.conference_hangup_clicked.disconnect()
            w.log.disconnect()
            w.deleteLater()
            self.participant_left.emit(ccall.name)
        else:
            w.update_conference_data(ccall)

    def _add_conference_participant(self, ccall: ConferenceCall):
        itsme = self.account_id == int(ccall.accountId) if ccall.accountId else False
        w = ConferenceParticipantWidget(self, ccall, itsme)
        w.listening_clicked.connect(self._on_participant_listening_clicked)
        w.mute_clicked.connect(self._on_participant_mute_clicked)
        w.want_to_talk_clicked.connect(self._on_participant_want_to_talk_clicked)
        w.participant_hangup_clicked.connect(self._on_participant_hangup_clicked)
        w.conference_listening_clicked.connect(self._on_conference_listening_clicked)
        w.conference_mute_clicked.connect(self._on_conference_mute_clicked)
        w.conference_hangup_clicked.connect(self._on_conference_hangup_clicked)
        w.record_requested.connect(self._on_record_requested)
        w.log.connect(self.log)
        self.participants[ccall.id] = w
        if itsme:  # put me on top
            self.teilnehmer_layout.insertWidget(0, w)
            w.toolButton_record.setChecked(self.is_recording)
        else:
            self.teilnehmer_layout.addWidget(w)
        self.log.emit("ACTIVECALLWIDGET", f"new conference participant, account={ccall.accountId}, ccall_id={ccall.id}, name={ccall.name}{' (ADMIN)' if ccall.admin else ''}{' (ME!)' if itsme else ''}")

    def _update_dauer_label(self):
        elapsed = self._start_time.secsTo(QDateTime.currentDateTime())
        self.label_dauer_anruf.setText(utils.format_duration(elapsed))

    def _on_answer_requested(self):
        self.log.emit("ACTIVECALLWIDGET", f"answer requested: {self.call_id}")
        self.answer_requested.emit(self.call_id)

    def _on_hangup_requested(self):
        self.log.emit("ACTIVECALLWIDGET", f"hangup requested: {self.call_id}")
        self.hangup_requested.emit(self.call_id)

    def _on_mute_requested(self, checked: bool):
        self.log.emit("ACTIVECALLWIDGET", f"mute toggled: {self.call_id} - {checked}")
        self.mute_requested.emit(self.call_id, checked)

    def _on_dialpad_clicked(self, s: str):
        self.log.emit("ACTIVECALLWIDGET", f"dialpad requested: {s}")
        self.dialpad_clicked.emit(self.call_id, s)

    def _on_record_requested(self, checked: bool):
        self.log.emit("ACTIVECALLWIDGET", f"record toggled: {self.call_id} - {checked}")
        self.is_recording = checked
        self.record_requested.emit(self.call_id, checked)

    def _on_participant_listening_clicked(self, participant_id: str, listening: bool):
        self.log.emit("ACTIVECALLWIDGET", f"participant listening toggled: {self.call_id}")
        self.participant_listening_requested.emit(self.call_id, participant_id, listening)

    def _on_participant_mute_clicked(self, participant_id: str, muted: bool):
        self.log.emit("ACTIVECALLWIDGET", f"participant mute change toggled: {self.room_id}/{participant_id}")
        self.participant_mute_requested.emit(self.room_id, participant_id, muted)

    def _on_participant_want_to_talk_clicked(self, participant_id: str):
        self.log.emit("ACTIVECALLWIDGET", f"participant want to talk toggled: {self.call_id}/{participant_id}")
        self.participant_want_to_talk_requested.emit(self.call_id, participant_id)

    def _on_participant_hangup_clicked(self, participant_id: str):
        self.log.emit("ACTIVECALLWIDGET", f"participant hangup toggled: {self.call_id}/{participant_id}")
        self.participant_hangup_requested.emit(self.call_id, participant_id)

    def _on_conference_listening_clicked(self, listening: bool):
        self.log.emit("ACTIVECALLWIDGET", f"conference listening toggled: {self.call_id}")
        self.conference_listening_requested.emit(self.call_id, listening)

    def _on_conference_mute_clicked(self, muted: bool):
        self.log.emit("ACTIVECALLWIDGET", f"conference mute toggled: {self.call_id}")
        self.conference_mute_requested.emit(self.room_id, self.call_id, muted)

    def _on_conference_hangup_clicked(self):
        self.log.emit("ACTIVECALLWIDGET", f"conference hangup requested in room {self.room_id}")
        self.conference_hangup_requested.emit(self.room_id)
