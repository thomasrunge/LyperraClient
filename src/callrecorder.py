# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Aufnahme von Telefonaten in zwei getrennte, zeitlich synchrone WAV-Spuren.

Spur "local": das eigene Mikrofon (nur solange es nicht stummgeschaltet ist)
Spur "remote": alles, was von der Gegenseite kommt (bei einer Konferenz der Mix der anderen)

Nach dem Ende der Aufnahme entsteht daraus eine Stereo-Datei (links local, rechts remote).
pjsua2 kann Quellen nicht auf Kanäle verteilen, darum werden die fertigen Mono-Spuren im Hintergrund
verschachtelt. Ist die Stereo-Datei erfolgreich geschrieben, werden die Mono-Dateien gelöscht.
Schlägt das fehl, bleiben sie liegen.

Synchronität: pjmedia schreibt nur dann Frames in eine Datei, wenn gerade eine Quelle sendet.
Bei Mute, Hold oder Unterbrechungen der Gegenseite würde die Spur also kürzer werden. Darum läuft
auf beiden Spuren die ganze Zeit zusätzlich eine Stille-Quelle mit; Stille plus Signal ergibt das
Signal. So sind beide Dateien immer gleich lang und Zeitstempel in beiden Spuren stimmen überein.

Dieses Modul kennt SipClient/SipCall nicht. Der Qt-Teil (CallRecordingManager) hängt sich
nur an deren öffentliche Signale und liest über pjsua2 die Medien aus dem Call.
"""

import hashlib
import re
import threading
import time
import wave
from array import array
from pathlib import Path

import pjsua2 as pj
from PySide6 import QtCore


def _ensure_pj_thread(sip_client) -> None:
    """pjlib verlangt, dass fremde Threads (z. B. der Qt-Hauptthread) registriert sind.

    Endpoint.instance() darf nur aufgerufen werden, wenn es einen Endpoint gibt: ohne
    Endpoint endet der Aufruf unter Windows in einem Stack Overflow statt in einem pj.Error."""
    ep = getattr(sip_client, "ep", None)
    if ep is None:
        return
    try:
        if not ep.libIsThreadRegistered():
            ep.libRegisterThread("qt-callrecorder")
    except pj.Error:
        pass


def _wav_finalized(path: Path) -> bool:
    """Ist die WAV-Datei vollständig geschrieben?

    pjmedia trägt die Größen erst beim Schließen in den Header ein, erst die Gesamtgröße und dann
    die Datenlänge. Vorher lehnt wave die Datei ab oder sieht (zwischen den beiden Schritten) noch
    keine Daten. Fertig ist sie, wenn die im Header genannte Datenmenge zur Dateigröße passt."""
    try:
        with wave.open(str(path), "rb") as w:
            data_bytes = w.getnframes() * w.getsampwidth() * w.getnchannels()
        return path.stat().st_size - data_bytes < 1024  # der Rest ist nur der Header
    except (wave.Error, EOFError):
        return False
    except OSError:
        return True  # Datei fehlt: nichts mehr zu warten


def write_stereo_wav(left_path: Path, right_path: Path, out_path: Path) -> float:
    """Verschachtelt zwei Mono-WAVs zu einer Stereo-WAV und gibt deren Dauer in Sekunden zurück.

    Die kürzere Spur wird mit Stille aufgefüllt. Geschrieben wird zuerst in eine .part-Datei und dann
    umbenannt, damit unter dem endgültigen Namen nie eine halbe Datei liegt."""
    block_frames = 16000
    tmp = out_path.with_name(out_path.name + ".part")
    try:
        with wave.open(str(left_path), "rb") as left, wave.open(str(right_path), "rb") as right:
            for track in (left, right):
                if (track.getnchannels(), track.getsampwidth()) != (1, 2):
                    raise ValueError("erwartet wird 16-Bit-Mono-PCM")
            if left.getframerate() != right.getframerate():
                raise ValueError(f"unterschiedliche Abtastraten: {left.getframerate()} und {right.getframerate()} Hz")
            frames = max(left.getnframes(), right.getnframes())
            with wave.open(str(tmp), "wb") as out:
                out.setnchannels(2)
                out.setsampwidth(2)
                out.setframerate(left.getframerate())
                for start in range(0, frames, block_frames):
                    count = min(block_frames, frames - start)
                    block = array("h", bytes(count * 4))  # je Frame zwei 16-Bit-Werte: links, rechts
                    block[0::2] = _read_padded(left, count)
                    block[1::2] = _read_padded(right, count)
                    out.writeframesraw(block.tobytes())
            tmp.replace(out_path)
            return frames / left.getframerate()
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _read_padded(track: wave.Wave_read, count: int) -> array:
    """Liest count Samples; hinter dem Ende der Spur wird mit Stille aufgefüllt."""
    data = track.readframes(count)
    return array("h", data + bytes(count * 2 - len(data)))


class _StereoJob(threading.Thread):
    """Baut im Hintergrund aus den beiden Mono-Spuren einer beendeten Aufnahme die Stereo-Datei
    und löscht danach die Mono-Spuren.

    Gelöscht wird nur, wenn beide Mono-Spuren vollständig waren und die Stereo-Datei fehlerfrei
    geschrieben wurde. In jedem anderen Fall bleiben die Mono-Spuren liegen.

    Kein Daemon-Thread: Beim Beenden der App wartet Python, bis die Datei fertig geschrieben ist."""

    def __init__(self, local: Path, remote: Path, stereo: Path, on_done, finalize_timeout: float = 3.0):
        super().__init__(name="callrecorder-stereo")
        self._local = local
        self._remote = remote
        self._stereo = stereo
        self._on_done = on_done  # (Pfad, Dauer in Sekunden, Fehlertext oder "")
        self._finalize_timeout = finalize_timeout

    def run(self) -> None:
        seconds, error = 0.0, ""
        if not self._wait_for_mono_tracks():
            error = "Stereo-Datei nicht erstellt, die Mono-Spuren sind unvollständig"
        else:
            try:
                seconds = write_stereo_wav(self._local, self._remote, self._stereo)
            except (OSError, ValueError, wave.Error, EOFError) as ex:
                error = f"Stereo-Datei fehlgeschlagen: {str(ex) or type(ex).__name__}"
            else:
                error = self._delete_mono_tracks()
        try:
            self._on_done(str(self._stereo), seconds, error)
        except RuntimeError:
            pass  # der Empfänger (QObject) existiert nicht mehr

    def _wait_for_mono_tracks(self) -> bool:
        """pjmedia schließt die Mono-Dateien asynchron. Vorher fehlt der letzte Block."""
        deadline = time.monotonic() + self._finalize_timeout
        while not (_wav_finalized(self._local) and _wav_finalized(self._remote)):
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.02)
        return True

    def _delete_mono_tracks(self) -> str:
        try:
            self._local.unlink()
            self._remote.unlink()
        except OSError as ex:
            return f"Stereo-Datei geschrieben, aber Mono-Spuren nicht gelöscht: {ex}"
        return ""


class _SilenceSource:
    """Endlos laufende Stille. Nativer Player auf einer geloopten WAV-Datei, damit im
    Audio-Thread kein Python-Code (und kein GIL) beteiligt ist."""

    _RATE = 16000  # der Player resampelt bei Bedarf auf die Rate der Conference Bridge

    def __init__(self, directory: Path):
        path = directory / ".silence.wav"
        expected = 44 + self._RATE * 2
        if not path.exists() or path.stat().st_size != expected:
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(self._RATE)
                w.writeframes(bytes(self._RATE * 2))  # 1 s
        self._player: pj.AudioMediaPlayer | None = pj.AudioMediaPlayer()
        self._player.createPlayer(str(path))  # ohne NO_LOOP-Flag: Endlosschleife

    def connect(self, sink: pj.AudioMedia) -> None:
        self._player.startTransmit(sink)

    def disconnect(self, sink: pj.AudioMedia) -> None:
        try:
            self._player.stopTransmit(sink)
        except pj.Error:
            pass

    def close(self) -> None:
        self._player = None


class _Track:
    """Eine WAV-Datei: dauerhaft Stille plus (solange verbunden) genau eine echte Quelle."""

    def __init__(self, path: Path, silence: _SilenceSource):
        self.path = path
        self._silence = silence
        self._recorder: pj.AudioMediaRecorder | None = pj.AudioMediaRecorder()
        self._recorder.createRecorder(str(path))
        self._silence.connect(self._recorder)
        self._source: pj.AudioMedia | None = None

    def connect(self, source: pj.AudioMedia) -> None:
        self.disconnect()
        source.startTransmit(self._recorder)
        self._source = source

    def disconnect(self) -> None:
        source, self._source = self._source, None
        if source is None or self._recorder is None:
            return
        try:
            source.stopTransmit(self._recorder)
        except pj.Error:
            pass  # Quelle ist schon weg (Call beendet, Port entfernt)

    def close(self) -> None:
        self.disconnect()
        if self._recorder is not None:
            self._silence.disconnect(self._recorder)
        # Das Zerstören des Recorders schließt die Datei und schreibt den WAV-Header fertig.
        self._recorder = None


class CallRecorder:
    """Nimmt einen einzelnen Call auf zwei Spuren auf. stereo_path ist nur der Zielname der
    Stereo-Datei; geschrieben wird sie nach close() von einem _StereoJob, der danach die beiden
    Mono-Dateien löscht."""

    def __init__(self, directory: Path, basename: str):
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.local_path = directory / f"{basename}_local.wav"
        self.remote_path = directory / f"{basename}_remote.wav"
        self.stereo_path = directory / f"{basename}_stereo.wav"
        self._silence = _SilenceSource(directory)
        self._local = _Track(self.local_path, self._silence)
        self._remote = _Track(self.remote_path, self._silence)
        self._local_media: pj.AudioMedia | None = None
        self._muted = False
        self._closed = False

    @property
    def is_attached(self) -> bool:
        return self._local_media is not None

    def attach(self, remote: pj.AudioMedia, local: pj.AudioMedia, *, local_muted: bool = False) -> None:
        """Beginnt (bzw. setzt fort) die Aufnahme. Darf mehrfach aufgerufen werden, z. B. nach Hold/Resume."""
        if self._closed:
            return
        self._remote.connect(remote)
        self._local_media = local
        self._muted = local_muted
        if local_muted:
            self._local.disconnect()
        else:
            self._local.connect(local)

    def detach(self) -> None:
        """Pausiert die echten Quellen. Die Dateien bleiben offen und laufen mit Stille weiter."""
        self._local.disconnect()
        self._remote.disconnect()
        self._local_media = None

    def set_local_muted(self, muted: bool) -> None:
        if self._closed or muted == self._muted:
            return
        self._muted = muted
        if self._local_media is None:
            return  # pausiert, attach() berücksichtigt den Zustand
        if muted:
            self._local.disconnect()
        else:
            self._local.connect(self._local_media)

    def close(self, wait: float = 0.0) -> None:
        """Beendet die Aufnahme. pjmedia schließt die Dateien asynchron; mit wait (Sekunden)
        wird darauf gewartet, dass die WAV-Header fertig sind (nötig vor libDestroy)."""
        if self._closed:
            return
        self._closed = True
        self._local_media = None
        self._local.close()
        self._remote.close()
        self._silence.close()
        deadline = time.monotonic() + wait
        while time.monotonic() < deadline and not (
                _wav_finalized(self.local_path) and _wav_finalized(self.remote_path)):
            time.sleep(0.01)


class CallRecordingManager(QtCore.QObject):
    """Verbindet SipClient-Signale mit CallRecorder-Instanzen (eine pro Call).

    Aufgenommen werden nur Calls, die mit set_call_recording() ausdrücklich dafür markiert wurden.
    Ein anderer Call, auf den gewechselt wird, bleibt ohne eigene Markierung unaufgenommen."""

    log = QtCore.Signal(str, str)
    _stereo_done = QtCore.Signal(str, float, str)  # vom Hintergrund-Thread in den Qt-Thread

    def __init__(self, sip_client, directory: Path, parent=None):
        super().__init__(parent)
        self._sip = sip_client
        self._directory = Path(directory)
        # Die Markierung hängt am Call-Objekt und nicht an der pjsua-Nummer: pjsua vergibt die
        # Nummern neu, ein späterer Anruf darf die Markierung nicht erben.
        self._wanted: set = set()
        self._recorders: dict[int, CallRecorder] = {}
        self._active: dict[int, object] = {}  # Calls mit aktiven, nicht gehaltenen Medien
        self._stereo_jobs: list[_StereoJob] = []
        self._stereo_done.connect(self._on_stereo_done, QtCore.Qt.ConnectionType.QueuedConnection)

        sip_client.call_media_state_changed.connect(self._on_media_state)
        sip_client.call_hold_changed.connect(self._on_hold)
        sip_client.call_muted_changed.connect(self._on_muted)
        sip_client.call_state_changed.connect(self._on_call_state)

    def set_call_recording(self, call, wanted: bool) -> None:
        """Schaltet die Aufnahme für genau diesen Call ein oder aus.

        Ein: Läuft das Gespräch schon, beginnt die Aufnahme sofort, sonst sobald es zustande kommt.
        Bei Hold pausiert sie und läuft nach dem Zurückwechseln in derselben Datei weiter.
        Aus: Die Aufnahme dieses Calls wird beendet. Erneutes Einschalten legt eine neue Datei an."""
        _ensure_pj_thread(self._sip)
        call_id = self._safe_id(call)
        if wanted:
            self._wanted.add(call)
            if call_id in self._active:
                self._attach(call)
        else:
            self._wanted.discard(call)
            self._close(call_id)

    def set_directory(self, directory: Path) -> None:
        self._directory = Path(directory)

    def stop_all(self) -> None:
        """Beendet alle Aufnahmen und löscht alle Markierungen. Danach sind alle Dateien fertig,
        auch die Stereo-Dateien."""
        self._wanted.clear()
        for call_id in list(self._recorders):
            self._close(call_id, wait=1.0)
        for job in self._stereo_jobs:
            job.join(timeout=30.0)
        self._stereo_jobs = [job for job in self._stereo_jobs if job.is_alive()]

    # ---- Slots ----

    def _on_media_state(self, call, connected: bool) -> None:
        _ensure_pj_thread(self._sip)
        call_id = self._safe_id(call)
        if call_id is None:
            return
        if not connected:
            self._active.pop(call_id, None)
            rec = self._recorders.get(call_id)
            if rec is not None:
                rec.detach()
            return
        self._active[call_id] = call
        if call in self._wanted:
            self._attach(call)

    def _attach(self, call) -> None:
        """Startet bzw. setzt die Aufnahme fort, aber erst wenn der Call wirklich zustande gekommen ist.

        Die Medien werden schon bei Early Media aktiv (Freiton/Ansagen der Anlage vor dem Abheben).
        Das gehört nicht ins Gespräch, darum wird erst ab CONFIRMED aufgenommen."""
        try:
            call_id = call.getId()
            if not self._is_confirmed(call):
                return  # on_call_state(CONFIRMED) holt das nach
            rec = self._recorders.get(call_id)
            remote = self._remote_media(call)
            if remote is None:
                return
            if rec is None:
                rec = self._recorders[call_id] = CallRecorder(self._directory, self._unique_basename(call))
                self.log.emit("REC", f"Aufnahme gestartet: {rec.local_path.parent} ({rec.local_path.stem[:-6]})")
            local = self._sip.ep.audDevManager().getCaptureDevMedia()
            rec.attach(remote, local, local_muted=bool(getattr(call, "muted", False)))
        except (pj.Error, OSError) as ex:
            self.log.emit("REC", f"Aufnahme fehlgeschlagen: {ex}")

    def _on_hold(self, call, held: bool) -> None:
        if not held:
            return  # Fortsetzen läuft über call_media_state_changed
        _ensure_pj_thread(self._sip)
        call_id = self._safe_id(call)
        self._active.pop(call_id, None)
        rec = self._recorders.get(call_id)
        if rec is not None:
            rec.detach()

    def _on_muted(self, call, muted: bool) -> None:
        _ensure_pj_thread(self._sip)
        rec = self._recorders.get(self._safe_id(call))
        if rec is not None:
            try:
                rec.set_local_muted(muted)
            except pj.Error as ex:
                self.log.emit("REC", f"Mute-Umschaltung fehlgeschlagen: {ex}")

    def _on_call_state(self, call, state_text: str) -> None:
        if state_text == "CONFIRMED":
            _ensure_pj_thread(self._sip)
            if call in self._wanted and self._safe_id(call) in self._active:
                self._attach(call)  # Medien waren schon (als Early Media) aktiv, jetzt ist der Call wirklich da
            return
        if state_text != "DISCONNECTED":
            return
        _ensure_pj_thread(self._sip)
        call_id = self._safe_id(call)
        self._wanted.discard(call)
        self._active.pop(call_id, None)
        if call_id in self._recorders:
            self._close(call_id)

    # ---- Hilfsfunktionen ----

    def _close(self, call_id: int, wait: float = 0.0) -> None:
        rec = self._recorders.pop(call_id, None)
        if rec is None:
            return
        _ensure_pj_thread(self._sip)
        rec.close(wait)
        self.log.emit("REC", f"Aufnahme beendet: {rec.local_path.name}, {rec.remote_path.name}")
        self._stereo_jobs = [job for job in self._stereo_jobs if job.is_alive()]
        job = _StereoJob(rec.local_path, rec.remote_path, rec.stereo_path, self._stereo_done.emit)
        self._stereo_jobs.append(job)
        job.start()

    def _unique_basename(self, call) -> str:
        """Der Zeitstempel im Namen ist sekundengenau. Wird die Aufnahme desselben Calls in derselben
        Sekunde aus- und wieder eingeschaltet, bekäme sie sonst die Dateien der vorigen Aufnahme."""
        base = name = self._basename(call)
        number = 2
        while any((self._directory / f"{name}_{part}.wav").exists() for part in ("local", "remote", "stereo")):
            name = f"{base}-{number}"
            number += 1
        return name

    def _on_stereo_done(self, path: str, seconds: float, error: str) -> None:
        name = Path(path).name
        if error:
            self.log.emit("REC", f"{error} ({name})")
        else:
            self.log.emit("REC", f"Stereo-Datei geschrieben: {name} "
                                 f"({int(seconds) // 60:02d}:{int(seconds) % 60:02d}), Mono-Spuren gelöscht")

    @staticmethod
    def _is_confirmed(call) -> bool:
        try:
            return call.getInfo().state == pj.PJSIP_INV_STATE_CONFIRMED
        except pj.Error:
            return False

    @staticmethod
    def _safe_id(call) -> int | None:
        try:
            return call.getId()
        except pj.Error:
            return None

    @staticmethod
    def _remote_media(call) -> pj.AudioMedia | None:
        # ci muss in einer Variable leben: bei einem Temporary gibt SWIG die media-Einträge sofort frei.
        ci = call.getInfo()
        for mi in ci.media:
            if mi.type == pj.PJMEDIA_TYPE_AUDIO and mi.status == pj.PJSUA_CALL_MEDIA_ACTIVE:
                return call.getAudioMedia(mi.index)
        return None

    @staticmethod
    def _basename(call) -> str:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        try:
            ci = call.getInfo()
            match = re.search(r"sips?:([^@;>]+)@", ci.remoteUri or "")
            remote = match.group(1) if match else "unbekannt"
            uid = hashlib.sha1((ci.callIdString or str(ci.id)).encode()).hexdigest()[:8]
        except pj.Error:
            remote, uid = "unbekannt", hashlib.sha1(str(time.time_ns()).encode()).hexdigest()[:8]
        remote = re.sub(r"[^A-Za-z0-9+_-]", "_", remote)[:32]
        return f"{stamp}_{remote}_{uid}"
