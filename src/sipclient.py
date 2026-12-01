# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import time
import pjsua2 as pj
from PySide6 import QtCore
from pathlib import Path
from tones import ToneManager, ToneType


class _SipSignals(QtCore.QObject):
    reg_state_changed = QtCore.Signal(bool, str)
    incoming_call = QtCore.Signal(object)          # SipCall
    call_state_changed = QtCore.Signal(object, str)
    call_media_state_changed = QtCore.Signal(object, bool)
    call_hold_changed = QtCore.Signal(object, bool)
    call_muted_changed = QtCore.Signal(object, bool)
    log = QtCore.Signal(str, str)


class _EofPlayer(pj.AudioMediaPlayer):
    def __init__(self, owner: "AudioPlayer", loop: bool):
        super().__init__()
        self._owner = owner
        self._loop = loop

    def onEof2(self) -> None:
        if self._owner and not self._loop:
            self._owner.stop()


class AudioPlayer:

    def __init__(self, signals: _SipSignals | None = None):
        self._signals = signals
        self._player: pj.AudioMediaPlayer | None = None
        self._playing = False

    @property
    def is_playing(self) -> bool:
        return self._playing

    def play(self, path: Path, *, loop: bool = True) -> bool:
        self.stop()
        try:
            ep = pj.Endpoint.instance()
        except Exception as ex:
            self._log(f"no endpoint: {ex}")
            return False

        try:
            player = _EofPlayer(self, loop)
            flags = 0 if loop else pj.PJMEDIA_FILE_NO_LOOP
            player.createPlayer(str(path), flags)

            playback = ep.audDevManager().getPlaybackDevMedia()
            player.startTransmit(playback)

            self._player = player
            self._playing = True
            self._log(f"play: {path} (loop={loop})")
            return True
        except pj.Error as ex:
            self._log(f"play failed: {ex}")
            self._player = None
            self._playing = False
            return False

    def stop(self) -> None:
        if self._player is None:
            self._playing = False
            return
        try:
            ep = pj.Endpoint.instance()
            playback = ep.audDevManager().getPlaybackDevMedia()
            self._player.stopTransmit(playback)
        except Exception:
            pass
        try:
            self._player = None
        except Exception:
            self._player = None
        self._playing = False
        self._log("play stopped")

    def _log(self, msg: str) -> None:
        if self._signals is not None:
            self._signals.log.emit("SIP-AUDIO", msg)


class SipCall(pj.Call):
    def __init__(self, account: "SipAccount", signals: _SipSignals, call_id=pj.PJSUA_INVALID_ID):
        super().__init__(account, call_id)
        self.account = account
        self.signals = signals
        self.created_at = time.monotonic()
        self.on_hold = False
        self.muted = False

    def set_muted(self, muted: bool) -> None:
        try:
            ci = self.getInfo()
        except pj.Error:
            return

        for mi in ci.media:
            if mi.type == pj.PJMEDIA_TYPE_AUDIO and mi.status == pj.PJSUA_CALL_MEDIA_ACTIVE:
                try:
                    mgr = pj.Endpoint.instance().audDevManager()
                    cap = mgr.getCaptureDevMedia()
                    am = self.getAudioMedia(mi.index)
                    if muted:
                        cap.stopTransmit(am)
                    else:
                        cap.startTransmit(am)
                    self.muted = muted
                    self.signals.call_muted_changed.emit(self, muted)
                except pj.Error as ex:
                    self.signals.log.emit("SIP", f"mute failed: {ex}")

        self.signals.log.emit("SIP", f"{'MUTE' if muted else 'UNMUTE'} Call {self.getId()}")

    def onCallState(self, prm):
        ci = self.getInfo()
        self.signals.call_state_changed.emit(self, ci.stateText)
        if ci.state == pj.PJSIP_INV_STATE_DISCONNECTED:
            self.account.active_calls.discard(self)
            if self.account.active_call is self:
                self.account.active_call = None

    def onCallMediaState(self, prm):
        ci = self.getInfo()
        ep = pj.Endpoint.instance()
        is_active_call = self.account.active_call is self
        connected = False
        held = False
        for mi in ci.media:
            if mi.type != pj.PJMEDIA_TYPE_AUDIO:
                continue
            if mi.status == pj.PJSUA_CALL_MEDIA_ACTIVE:
                if is_active_call:
                    am = self.getAudioMedia(mi.index)
                    am.startTransmit(ep.audDevManager().getPlaybackDevMedia())
                    if not self.muted:
                        ep.audDevManager().getCaptureDevMedia().startTransmit(am)
                    connected = True
            elif mi.status in (pj.PJSUA_CALL_MEDIA_LOCAL_HOLD, pj.PJSUA_CALL_MEDIA_REMOTE_HOLD):
                held = True

        if held != self.on_hold:
            self.on_hold = held
            self.signals.call_hold_changed.emit(self, held)

        self.signals.call_media_state_changed.emit(self, connected)

    def _disconnect_audio(self) -> None:
        try:
            ci = self.getInfo()
        except pj.Error:
            return
        ep = pj.Endpoint.instance()
        for mi in ci.media:
            if mi.type == pj.PJMEDIA_TYPE_AUDIO and mi.status == pj.PJSUA_CALL_MEDIA_ACTIVE:
                try:
                    am = self.getAudioMedia(mi.index)
                    am.stopTransmit(ep.audDevManager().getPlaybackDevMedia())
                    ep.audDevManager().getCaptureDevMedia().stopTransmit(am)
                except pj.Error:
                    pass

    def _connect_audio(self) -> None:
        try:
            ci = self.getInfo()
        except pj.Error:
            return
        ep = pj.Endpoint.instance()
        for mi in ci.media:
            if mi.type == pj.PJMEDIA_TYPE_AUDIO and mi.status == pj.PJSUA_CALL_MEDIA_ACTIVE:
                am = self.getAudioMedia(mi.index)
                am.startTransmit(ep.audDevManager().getPlaybackDevMedia())
                if not self.muted:
                    ep.audDevManager().getCaptureDevMedia().startTransmit(am)

    def hold(self) -> None:
        if self.on_hold:
            return
        self._disconnect_audio()
        try:
            self.setHold(pj.CallOpParam())
            self.on_hold = True
            self.signals.call_hold_changed.emit(self, True)
            self.signals.log.emit("SIP", f"HOLD Call {self.getId()}")
        except pj.Error as ex:
            self.signals.log.emit("SIP", f"HOLD failed: {ex}")

    def resume(self) -> None:
        try:
            prm = pj.CallOpParam(True)
            prm.opt.flag = pj.PJSUA_CALL_UNHOLD
            self.reinvite(prm)
            self.signals.log.emit("SIP", f"RESUME Call {self.getId()}")
        except pj.Error as ex:
            self.signals.log.emit("SIP", f"RESUME failed: {ex}")

    def accept_call(self, code: int = 200):
        if code // 100 == 2:
            # hold current call, make new call active
            if self.account.active_call is not None and self.account.active_call is not self:
                self.account.active_call.hold()
            self.account.active_call = self
        prm = pj.CallOpParam()
        prm.statusCode = code
        super().answer(prm)

    def safe_hangup(self):
        was_active = self.account.active_call is self
        try:
            ci = self.getInfo()
            if ci.state != pj.PJSIP_INV_STATE_DISCONNECTED:
                self.hangup(pj.CallOpParam())
                self.signals.log.emit("SIP", f"HANGUP {ci.id}")
        except pj.Error as ex:
            self.signals.log.emit("SIP", f"HANGUP failed: {ex}")
        finally:
            self.account.active_calls.discard(self)
            if was_active:
                self.account.active_call = None

    def send_dtmf(self, digits: str, *, method: int = pj.PJSUA_DTMF_METHOD_RFC2833, duration: int = 160,
                  local_feedback: bool = True) -> bool:
        digits = (digits or "").strip()
        if not digits:
            return False
        try:
            ci = self.getInfo()
            if ci.state != pj.PJSIP_INV_STATE_CONFIRMED:
                self.signals.log.emit("SIP", f"DTMF ignored, state={ci.stateText}")
                return False

            if self.on_hold:
                self.signals.log.emit("SIP", "DTMF ignored, call on hold")
                return False

            param = pj.CallSendDtmfParam()
            param.digits = digits
            param.method = method
            param.duration = duration
            self.sendDtmf(param)

            if local_feedback:
                # should we play all?
                d = digits[0]
                d_name = {"*": "STAR", "#": "POUND"}.get(d, d)
                SipClient.instance().play_tone_name(ToneType[f"DTMF_{d_name}"])

            self.signals.log.emit("SIP", f"DTMF -> {digits!r} (call {ci.id}, method={method})")
            return True
        except pj.Error as ex:
            self.signals.log.emit("SIP", f"DTMF failed: {ex}")
            return False


class SipAccount(pj.Account):
    def __init__(self, signals: _SipSignals):
        super().__init__()
        self.signals = signals
        self.active_calls: set[SipCall] = set()
        self.active_call: SipCall | None = None

    def get_call(self, call_id: int) -> SipCall | None:
        for call in self.active_calls:
            if call.getId() == call_id:
                return call
        return None

    def switch_to(self, call: "SipCall") -> None:
        if call not in self.active_calls or call is self.active_call:
            return
        previous = self.active_call
        self.active_call = call
        if previous is not None:
            previous.hold()
        if call.on_hold:
            call.resume()
        else:
            call._connect_audio()
        previous_id = previous.getId() if previous is not None else None
        self.signals.log.emit("SIP", f"SWITCHING call {previous_id} -> {call.getId()}")

    def onRegState(self, prm):
        try:
            ai = self.getInfo()
            self.signals.reg_state_changed.emit(ai.regIsActive, ai.regStatusText)
        except Exception as ex:
            self.signals.reg_state_changed.emit(False, f"registration failed: {ex}")

    def onIncomingCall(self, prm):
        call = SipCall(self, self.signals, prm.callId)
        self.active_calls.add(call)
        self.signals.incoming_call.emit(call)


class SipClient(QtCore.QObject):
    _instance: "SipClient | None" = None

    def __init__(self, parent=None):
        super().__init__(parent)

        SipClient._instance = self

        self.signals = _SipSignals()
        self.reg_state_changed = self.signals.reg_state_changed
        self.incoming_call = self.signals.incoming_call
        self.call_state_changed = self.signals.call_state_changed
        self.call_media_state_changed = self.signals.call_media_state_changed
        self.call_hold_changed = self.signals.call_hold_changed
        self.call_muted_changed = self.signals.call_muted_changed
        self.log = self.signals.log

        self.ep: pj.Endpoint | None = None
        self.account: SipAccount | None = None
        self.player = AudioPlayer(self.signals)
        self._domain: str = ""
        self._port: int = 5061
        self.peername: str = ""

    @classmethod
    def instance(cls) -> "SipClient":
        if cls._instance is None:
            raise RuntimeError("SipClient not running!")
        return cls._instance

    def start(self, sip_user_id: str, sip_password: str, sip_ip: str, sip_port: int):
        if self.account is not None:
            self.signals.log.emit("SIP", "SipClient is running - skipping")
            return

        self._domain = sip_ip
        self._port = sip_port
        self.peername = f"SIP/{sip_user_id}"

        self.ep = pj.Endpoint()
        try:
            self.ep.libCreate()

            self._log_writer = None # SipLogWriter(self.signals)
            ep_cfg = pj.EpConfig()
            ep_cfg.logConfig.level = 4
            ep_cfg.logConfig.consoleLevel = 0
            # ep_cfg.logConfig.writer = self._log_writer
            self.ep.libInit(ep_cfg)

            try:
                tls_cfg = pj.TransportConfig()
                tls_cfg.port = 0
                self.ep.transportCreate(pj.PJSIP_TRANSPORT_TLS, tls_cfg)
            except pj.Error as ex:
                self.signals.log.emit("SIP", f"TLS transport not available: {ex.reason}")

            self.ep.libStart()

            acc_cfg = pj.AccountConfig()
            acc_cfg.idUri = f"sip:{sip_user_id}@{sip_ip}"
            registrar = f"sips:{sip_ip}:{sip_port};transport=tls"
            acc_cfg.regConfig.registrarUri = registrar
            acc_cfg.regConfig.timeout = 60
            acc_cfg.regConfig.retryInterval = 30
            acc_cfg.regConfig.firstRetryInterval = 30
            acc_cfg.mediaConfig.srtpUse = pj.PJMEDIA_SRTP_MANDATORY
            acc_cfg.mediaConfig.srtpSecureSignaling = 1

            cred = pj.AuthCredInfo("digest", "*", sip_user_id, 0, sip_password)
            acc_cfg.sipConfig.authCreds.append(cred)

            self.account = SipAccount(self.signals)
            self.account.create(acc_cfg)

        except Exception as ex:
            self.signals.log.emit("SIP", f"start failed: {ex}")
            self.stop()
            raise

    def is_active(self) -> bool:
        return self.account is not None

    def get_call(self, call_id: int) -> SipCall | None:
        if not self.account:
            return None
        return self.account.get_call(call_id)

    def play_tone_name(self, ttype: ToneType, *, loop: bool = False) -> bool:
        path = ToneManager.instance().get_tone_path(ttype)
        return self.play_tone(path, loop=loop)

    def play_tone(self, path: Path, *, loop: bool = False) -> bool:
        if self.ep is None:
            self.signals.log.emit("SIP", "play_tone: endpoint not started")
            return False
        if not path:
            return False
        return self.player.play(path, loop=loop)

    def stop_tone(self) -> None:
        self.player.stop()

    @property
    def is_playing(self) -> bool:
        return self.player.is_playing

    def place_call(self, number: str) -> SipCall | None:
        if self.account is None:
            self.signals.log.emit("SIP", "place_call: endpoint not started")
            return None

        if self.account.active_call is not None:
            self.account.active_call.hold()

        call = SipCall(self.account, self.signals)
        try:
            prm = pj.CallOpParam(True)
            call.makeCall(f"sips:{number}@{self._domain}:{self._port}", prm)
        except pj.Error as ex:
            self.signals.log.emit("SIP", f"place_call failed: {ex}")
            return None

        self.account.active_calls.add(call)
        self.account.active_call = call
        return call

    def hold_call(self, call: SipCall) -> None:
        call.hold()
        if self.account and self.account.active_call is call:
            self.account.active_call = None

    def resume_call(self, call: SipCall) -> None:
        if self.account is None:
            return
        self.account.switch_to(call)

    def switch_call(self, call: SipCall) -> None:
        if self.account is not None:
            self.account.switch_to(call)

    @property
    def active_call(self) -> SipCall | None:
        return self.account.active_call if self.account else None

    def list_audio_devices(self) -> list[dict]:
        if self.ep is None:
            self.signals.log.emit("SIP", "list_audio_devices: endpoint not started")
            return []
        adm = self.ep.audDevManager()
        out: list[dict] = []
        try:
            devs = adm.enumDev2()
            n = len(devs)
            for i in range(n):
                info = devs[i]
                out.append({
                    "index": i,
                    "name": str(info.name),
                    "input_count": int(info.inputCount),
                    "output_count": int(info.outputCount),
                    "driver": str(getattr(info, "driver", "") or ""),
                })
            del devs
        except pj.Error as ex:
            self.signals.log.emit("SIP", f"list_audio_devices failed: {ex}")
        return out

    def refresh_audio_devices(self) -> bool:
        if self.ep is None:
            self.signals.log.emit("SIP", "refresh_audio_devices: endpoint not started")
            return False
        try:
            self.ep.audDevManager().refreshDevs()
            return True
        except Exception as ex:
            self.signals.log.emit("SIP", f"refresh_audio_devices failed: {ex}")
            return False

    def set_audio_devices(self, capture_index: int | None = None, playback_index: int | None = None) -> bool:
        if self.ep is None:
            return False
        adm = self.ep.audDevManager()
        success = True

        if capture_index is not None:
            try:
                adm.setCaptureDev(int(capture_index))
            except pj.Error as ex:
                self.signals.log.emit("SIP", f"microphone error ({ex.status}): {ex.reason}")
                success = False

        if playback_index is not None:
            try:
                adm.setPlaybackDev(int(playback_index))
            except pj.Error as ex:
                self.signals.log.emit("SIP", f"speaker error ({ex.status}): {ex.reason}")
                success = False

        return success

    def stop(self):
        self.stop_tone()
        acc = self.account
        ep = self.ep
        self.account = None
        self.ep = None

        if acc is not None:
            try:
                for call in list(getattr(acc, "active_calls", set())):
                    try:
                        call.safe_hangup()
                    except Exception:
                        pass
                acc.active_calls.clear()
                acc.active_call = None
                try:
                    acc.shutdown()
                except Exception:
                    pass
            except Exception:
                pass

        if ep is not None:
            try:
                ep.libDestroy()
            except Exception:
                pass
        self._log_writer = None


class SipLogWriter(pj.LogWriter):
    def __init__(self, signals: _SipSignals):
        super().__init__()
        self.signals = signals

    def write(self, entry: pj.LogEntry):
        msg = entry.msg.strip()
        if msg:
            self.signals.log.emit("PJSUA2", msg)

