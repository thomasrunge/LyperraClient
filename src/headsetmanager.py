# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""
Headsets über reines HID (hidapi). Unterstützt wird jedes Headset mit genormter Telefonie-Collection
(USB-HID Usage Page 0x0B), mit Herstellerwissen zusätzlich Jabra PRO 935, Jabra Evolve2 40 und
EPOS IMPACT 5000 (Dongle IMPACT D1).

- HeadsetManager: sucht das Headset, erzeugt die passende Headset-Klasse und reicht deren
  Signale an die App weiter. Für die App bleibt er über Wiederverbindungen hinweg dasselbe Objekt.
- Headset: gemeinsame Funktionen aller Headsets nach USB-HID-Norm (Standard-Telefonie,
  Lautstärketasten, Anrufzustand). Bitpositionen werden aus dem Report-Deskriptor gelesen
  (siehe hidreport.py). Unbekannte Headsets laufen nur mit dieser Klasse.
- JabraHeadset, EposHeadset: Besonderheiten der Hersteller (Akku, Basis, HID-Modus, Macken).

Hook Switch ist ein ZUSTAND: das Gerät meldet "will off-hook/on-hook", der Host quittiert über
die LED Off-Hook. Echos des eigenen Zustands werden ignoriert.
"""

import os
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from PySide6.QtCore import QObject, Signal

import hidreport as hr
from hidreport import HidDescriptor, KIND_INPUT, KIND_OUTPUT, KIND_FEATURE


if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
    for folder in (Path(__file__).resolve().parent.parent, Path(__file__).resolve().parent):
        if (folder / "hidapi.dll").exists() or (folder / "libhidapi-0.dll").exists():
            try:
                os.add_dll_directory(str(folder))
            except Exception:
                pass

try:
    import hid
except Exception:
    hid = None


JABRA_VID = 0x0B0E  # GN Netcom / Jabra
EPOS_VID = 0x1395   # EPOS / Sennheiser Communications (DSEA A/S)
SUPPORTED_DEVICES = {   # (Vendor-ID, Produkt-ID) -> Name; getestete Geräte, werden bevorzugt
    (JABRA_VID, 0x1037): "Jabra PRO 935",
    (JABRA_VID, 0x0E41): "Jabra Evolve2 40",
    (EPOS_VID, 0x009C): "EPOS IMPACT 5000",
}

HID_MODE_KEEP = "keep"   # Modus des Geräts nicht verändern
HID_MODE_STD = "std"     # Standard-HID (Usage Page 0x0B) erzwingen
HID_MODE_GN = "gn"       # GN-HID (Usage Page 0xFF30) erzwingen

_READ_SIZE = 64
_READ_TIMEOUT_MS = 100
# Die Basis sendet pro Druck auf eine Lautstärketaste eine Salve von 4-7 Pulsen im
# Abstand von ~64 ms. Innerhalb dieses Fensters wird nur ein Event gemeldet.
_VOLUME_REPEAT_S = 0.25
# Drop gilt beim Klingeln als Abweisen. EPOS: Langer Druck auf die Verbindungstaste beim Klingeln
# sendet Button 7 und ~10 ms später einen Drop-Puls. Ein Drop innerhalb dieses Fensters gehört
# zum selben Abweisen.
_REJECT_REPEAT_S = 0.5
# EPOS: Das Headset setzt Mute zurück, während es Off-Hook übernimmt (Ansage "mute on", gleich
# danach "mute off"), auch wenn Mute erst nach der Off-Hook-Bestätigung kommt. Mit 1 s und 2 s
# Abstand bleibt Mute an, mit 0,5 s nicht (am IMPACT 5000 Go getestet). Mute wird so lange
# zurückgehalten.
_EPOS_MUTE_SETTLE_S = 1.0
# EPOS: Ohne EPOS Connect meldet der Dongle den Akkustand nur auf Abfrage (siehe hidreport.EPOS_QUERIES).
_EPOS_BATTERY_POLL_S = 60.0
# EPOS: Antwortet der Dongle mit "Akkustand unbekannt" (Headset nach dem Neuanmelden des Dongles beim
# Einsetzen/Entnehmen noch nicht wieder verbunden, ~13-15 s), wird nach dieser Zeit erneut gefragt.
_EPOS_BATTERY_RETRY_S = 5.0
# EPOS: Abfragen je Akku-Poll. "battery" liefert den Akkustand direkt, das Paar "poll_4d" + "poll_38"
# löst die Statusmeldung mit Akkustand und Ladeschale aus (siehe hidreport.EPOS_QUERIES).
_EPOS_BATTERY_QUERIES = ("battery", "poll_4d", "poll_38")


@dataclass
class HidEndpoint:
    """Ein geöffneter HID-Knoten (Linux: ein hidraw pro Interface, Windows: pro Collection)."""
    dev: object
    path: bytes
    usage_page: int
    descriptor: HidDescriptor
    label: str = ""
    write_lock: threading.Lock = field(default_factory=threading.Lock)


@dataclass
class Channel:
    """Bitbelegung eines Kanals (Telefonie oder Lautstärke), ermittelt aus dem Deskriptor."""
    name: str
    in_report_id: int | None = None
    out_report_id: int | None = None
    out_length: int = 0
    out_endpoint: HidEndpoint | None = None
    inputs: dict = field(default_factory=dict)    # name -> UsageLocation
    outputs: dict = field(default_factory=dict)   # name -> UsageLocation
    last: dict = field(default_factory=dict)      # name -> bool

    @property
    def has_input(self) -> bool:
        return self.in_report_id is not None

    @property
    def has_output(self) -> bool:
        return self.out_endpoint is not None and "off_hook" in self.outputs

    def changes(self, payload: bytes) -> dict:
        """Neue Werte aller Eingänge, die sich seit dem letzten Report geändert haben."""
        result = {}
        for name, loc in self.inputs.items():
            value = hr.is_active(payload, loc)
            if value != self.last.get(name, False):
                result[name] = value
            self.last[name] = value
        return result


_STD_INPUTS = {
    "hook": (hr.PAGE_TELEPHONY, 0x20),
    "mute": (hr.PAGE_TELEPHONY, 0x2F),
    "flash": (hr.PAGE_TELEPHONY, 0x21),
    "redial": (hr.PAGE_TELEPHONY, 0x24),
    "line": (hr.PAGE_TELEPHONY, 0x2A),
    "reject": (hr.PAGE_BUTTON, 0x07),     # Jabra: Variable-Bit, EPOS: Array mit Button 1
    "drop": (hr.PAGE_TELEPHONY, 0x26),    # Puls, gilt beim Klingeln als Abweisen
}
_STD_OUTPUTS = {
    "off_hook": (hr.PAGE_LED, 0x17),
    "mute": (hr.PAGE_LED, 0x09),
    "ring": (hr.PAGE_LED, 0x18),
    "ringer": (hr.PAGE_TELEPHONY, 0x9E),
}
_GN_INPUTS = {
    "hook": (hr.PAGE_GN_TELEPHONY, 0x20),
    "mute": (hr.PAGE_GN_TELEPHONY, 0x2F),
    "flash": (hr.PAGE_GN_TELEPHONY, 0x21),
    "redial": (hr.PAGE_GN_TELEPHONY, 0x24),
    "line": (hr.PAGE_GN_TELEPHONY, 0x2A),
    "reject": (hr.PAGE_GN_TELEPHONY, 0xFFFD),
}
_GN_OUTPUTS = {
    "off_hook": (hr.PAGE_GN_LED, 0x17),
    "mute": (hr.PAGE_GN_LED, 0x09),
    "ring": (hr.PAGE_GN_LED, 0x18),
    "ringer": (hr.PAGE_GN_TELEPHONY, 0x9E),
}
_CONSUMER_INPUTS = {
    "volume_up": (hr.PAGE_CONSUMER, 0xE9),
    "volume_down": (hr.PAGE_CONSUMER, 0xEA),
}
_GN_MODE_FEATURE = (hr.PAGE_GN_TELEPHONY, 0xFFFF)


def read_report_descriptor(dev) -> bytes:
    """Deskriptor über hidapi (ab 0.14) ermitteln, sonst b""."""
    getter = getattr(dev, "get_report_descriptor", None)
    if getter:
        try:
            raw = getter()
            if raw:
                return bytes(raw)
        except Exception:
            pass
    return b""


def open_hid_endpoints(devices: list[dict], log) -> list[HidEndpoint]:
    """Öffnet die HID-Knoten aus hid.enumerate() eines Geräts."""
    endpoints = []
    seen_paths = set()
    for d in devices:
        path = d.get("path")
        # Linux/hidraw: mehrere Collections teilen sich denselben Knoten -> nur einmal öffnen
        if not path or path in seen_paths:
            continue
        seen_paths.add(path)
        usage_page = d.get("usage_page", 0) or 0
        try:
            dev = hid.Device(path=path)
        except Exception as ex:
            log(f"Konnte HID-Pfad {path!r} (UsagePage 0x{usage_page:04x}) nicht öffnen: {ex}")
            continue
        raw = read_report_descriptor(dev)
        if not raw:
            log(f"Kein Report-Deskriptor für HID-Pfad {path!r} (UsagePage 0x{usage_page:04x}), "
                f"hidapi ≥ 0.14 erforderlich; Knoten wird übersprungen")
            try:
                dev.close()
            except Exception:
                pass
            continue
        endpoints.append(HidEndpoint(dev=dev, path=path, usage_page=usage_page,
                                     descriptor=HidDescriptor(raw), label=f"0x{usage_page:04x}"))
    return endpoints


def device_name(info: dict) -> str:
    """Name eines Geräts aus hid.enumerate(): bekannter Name, sonst Produktname vom Gerät."""
    vid, pid = info.get("vendor_id") or 0, info.get("product_id") or 0
    known = SUPPORTED_DEVICES.get((vid, pid))
    product = (info.get("product_string") or "").strip()
    return known or product or f"Headset {vid:04x}:{pid:04x}"


def device_key(info: dict) -> tuple:
    """Ein Gerät (Vendor-ID, Produkt-ID, Seriennummer), über alle seine HID-Knoten gleich."""
    return info.get("vendor_id"), info.get("product_id"), info.get("serial_number") or ""


def is_headset(info: dict) -> bool:
    """Getestetes Modell oder ein Knoten mit genormter Telefonie-Collection (Usage Page 0x0B)."""
    return device_key(info)[:2] in SUPPORTED_DEVICES or info.get("usage_page") == hr.PAGE_TELEPHONY


def select_headset(devices: list[dict], log, match=is_headset) -> list[dict]:
    """Headset unter den HID-Knoten aus hid.enumerate() wählen und alle seine Knoten liefern.

    Bei mehreren Headsets wird nur eines verwendet, getestete Modelle zuerst, sonst würden sich
    die Kanäle verschiedener Geräte vermischen.
    """
    names = {}   # device_key -> Name, in Reihenfolge der Enumeration
    for d in devices:
        if match(d):
            names.setdefault(device_key(d), device_name(d))
    keys = sorted(names, key=lambda k: k[:2] not in SUPPORTED_DEVICES)
    if not keys:
        return []
    if len(keys) > 1:
        log(f"Mehrere Headsets gefunden ({', '.join(names[k] for k in keys)}) - verwende {names[keys[0]]}")
    return [d for d in devices if device_key(d) == keys[0]]


def create_headset(vendor_id: int, endpoints: list[HidEndpoint], name: str | None = None,
                   hid_mode: str = HID_MODE_KEEP, log_raw: bool = True) -> "Headset":
    """Passende Headset-Klasse zum Hersteller erzeugen."""
    if vendor_id == JABRA_VID:
        return JabraHeadset(endpoints, name, log_raw, hid_mode)
    if vendor_id == EPOS_VID:
        return EposHeadset(endpoints, name, log_raw)
    return Headset(endpoints, name, log_raw)


class HeadsetSignals(QObject):
    """Signale, die Headset und HeadsetManager gemeinsam haben."""
    logger = Signal(str, str)
    cradle_changed = Signal(bool)              # True = entnommen (undocked), False = in Basis (docked)
    hook_off_pressed = Signal()                # Gerät will Off-Hook: Anruf annehmen / Leitung öffnen
    hook_on_pressed = Signal()                 # Gerät will On-Hook: Auflegen
    mute_pressed = Signal()                    # Mute-Taste gedrückt
    volume_up_pressed = Signal()               # Lauter-Taste gedrückt
    volume_down_pressed = Signal()             # Leiser-Taste gedrückt
    reject_call_pressed = Signal()             # Anruf abweisen gedrückt
    battery_changed = Signal(int, bool, bool)  # Ladestand in %, lädt, Akku schwach (nur bei Änderung)

    SIGNAL_NAMES = ("logger", "cradle_changed", "hook_off_pressed", "hook_on_pressed", "mute_pressed",
                    "volume_up_pressed", "volume_down_pressed", "reject_call_pressed", "battery_changed")

    def log(self, message: str):
        self.logger.emit("HEADSET", message)


class Headset(HeadsetSignals):
    """Gemeinsame Funktionen aller Headsets: Telefonie über den Standard-Kanal (Usage Page 0x0B),
    Lautstärketasten (Consumer, Usage Page 0x0C), Lese-Threads und der Anrufzustand.

    Ohne Endpunkte steht das Objekt für "kein Headset verbunden" und merkt sich nur den
    Anrufzustand, damit er nach dem Wiederverbinden übernommen werden kann.
    """

    def __init__(self, endpoints: list[HidEndpoint] = (), name: str | None = None, log_raw: bool = True):
        super().__init__()
        self.endpoints = list(endpoints)
        self.name = name
        self.log_raw = log_raw

        self.is_ringing = False
        self.ring_with_sound = True
        self.is_off_hook = False
        self.is_muted = False
        self.is_undocked: bool | None = None
        self.battery: hr.BatteryStatus | None = None
        self._lock = threading.RLock()
        self._clock = time.monotonic

        self._std = self._find_channel("STD", _STD_INPUTS, _STD_OUTPUTS)
        self._consumer = self._find_channel("Consumer", _CONSUMER_INPUTS, {})
        self._volume_pressed_at: dict = {}   # name -> Zeitpunkt des letzten Pulses
        self._last_reject: float | None = None   # Zeitpunkt des letzten gemeldeten Abweisens

        self._running = False
        self._threads: list[threading.Thread] = []

    # ------------------------------------------------------------------
    # Aufbau
    # ------------------------------------------------------------------
    def _find_channel(self, name: str, inputs: dict, outputs: dict) -> Channel:
        """Bits eines Kanals in den Deskriptoren suchen (Eingänge bzw. Ausgänge je in einem Report)."""
        ch = Channel(name)
        for ep in self.endpoints:
            desc = ep.descriptor
            for key, (page, usage) in inputs.items():
                loc = desc.find(KIND_INPUT, page, usage)
                if loc is None or key in ch.inputs or ch.in_report_id not in (None, loc.report_id):
                    continue
                ch.inputs[key] = loc
                ch.in_report_id = loc.report_id
            for key, (page, usage) in outputs.items():
                loc = desc.find(KIND_OUTPUT, page, usage)
                if loc is None or key in ch.outputs or ch.out_report_id not in (None, loc.report_id):
                    continue
                ch.outputs[key] = loc
                ch.out_report_id = loc.report_id
                ch.out_endpoint = ep
                ch.out_length = desc.report_length(KIND_OUTPUT, loc.report_id)
        return ch

    def _endpoint_for(self, kind: str, report_id: int, page: int) -> HidEndpoint | None:
        for ep in self.endpoints:
            if report_id in ep.descriptor.report_ids(kind) and ep.descriptor.has_usage_page(page):
                return ep
        return None

    def _telephony_channels(self) -> list[Channel]:
        return [self._std]

    def _output_channels(self) -> list[Channel]:
        """Kanäle, über die der Anrufzustand an das Gerät geht."""
        return [ch for ch in self._telephony_channels() if ch.has_output]

    def start(self, start_threads: bool = True):
        """Gerät in Ruhezustand setzen und Lese-Threads starten."""
        for ch in self._telephony_channels():
            if ch.inputs or ch.outputs:
                ins = ", ".join(f"{k}=bit{v.bit}" for k, v in ch.inputs.items())
                outs = ", ".join(f"{k}=bit{v.bit}" for k, v in ch.outputs.items())
                self.log(f"Kanal {ch.name}: In RID {ch.in_report_id} [{ins}] | "
                         f"Out RID {ch.out_report_id} [{outs}]")
        self._sync_state_to_device()

        self._running = True
        if start_threads:
            for ep in self.endpoints:
                t = threading.Thread(target=self._read_loop, args=(ep,), daemon=True, name=f"headset-{ep.label}")
                self._threads.append(t)
                t.start()

    def close(self):
        """Lese-Threads beenden, Gerät in Ruhezustand setzen und schließen."""
        self._running = False
        # Erst Lese-Threads beenden, dann schließen (hid_close während hid_read ist undefiniert)
        for t in self._threads:
            if t is not threading.current_thread():
                t.join(timeout=1.0)
        self._threads = []
        if not self.endpoints:
            return

        with self._lock:
            self.is_ringing = self.is_off_hook = self.is_muted = False
        self._sync_state_to_device()
        for ep in self.endpoints:
            try:
                ep.dev.close()
            except Exception:
                pass
        self.log("Headset-Verbindung geschlossen.")

    def is_connected(self) -> bool:
        """Prüft, ob HID-Endpunkte und ihre Lesethreads noch verfügbar sind."""
        if not self._running or not self.endpoints:
            return False
        if len(self._threads) != len(self.endpoints) or not all(t.is_alive() for t in self._threads):
            return False
        if hid is not None:
            try:
                paths = {device.get("path") for device in hid.enumerate()}
                return all(ep.path in paths for ep in self.endpoints)
            except Exception:
                pass
        return True

    # ------------------------------------------------------------------
    # Lesen und Auswerten
    # ------------------------------------------------------------------
    def _read_loop(self, ep: HidEndpoint):
        while self._running:
            try:
                data = ep.dev.read(_READ_SIZE, timeout=_READ_TIMEOUT_MS)
            except Exception as ex:
                if self._running:
                    self.log(f"Headset-Verbindung auf {ep.label} verloren: {ex}")
                break
            if data and self._running:
                try:
                    self.handle_report(bytes(data), ep)
                except Exception as ex:
                    self.log(f"Fehler bei Auswertung eines HID-Reports: {ex}")

    def handle_report(self, data: bytes, ep: HidEndpoint | None = None):
        if not data:
            return
        report_id, payload = data[0], data[1:]
        if self.log_raw:
            self.log(f"RAW HID [0x{report_id:02x}|{ep.label if ep else '?'}]: {data.hex(' ')}")

        for ch in self._telephony_channels():
            if ch.has_input and report_id == ch.in_report_id:
                self._handle_telephony(ch, payload)
                return
        if self._consumer.has_input and report_id == self._consumer.in_report_id:
            self._handle_volume(payload)
            return
        self._handle_vendor_report(data)

    def _handle_vendor_report(self, data: bytes):
        """Herstellerspezifische Reports (in den Unterklassen)."""

    def request_battery(self) -> bool:
        return False

    def _handle_telephony(self, ch: Channel, payload: bytes):
        changes = ch.changes(payload)
        if "hook" in changes:
            self._on_device_hook(changes["hook"], f"Hook Switch ({ch.name})")
        if changes.get("mute"):
            self.log("Mute-Taste gedrückt")
            self.mute_pressed.emit()
        if self._is_reject(changes):
            self.log("Anruf abweisen gedrückt")
            self.reject_call_pressed.emit()
        if "line" in changes:
            self.log(f"Line ({ch.name}) -> {int(changes['line'])}")
        for key in ("flash", "redial"):
            if changes.get(key):
                self.log(f"{key.capitalize()}-Taste gedrückt (ohne Funktion)")

    def _is_reject(self, changes: dict) -> bool:
        """Abweisen ist nicht genormt: Button 7 (Jabra, EPOS) oder Drop während des Klingelns."""
        now = self._clock()
        reject = bool(changes.get("reject"))
        if changes.get("drop") and not reject:
            if self._last_reject is not None and now - self._last_reject < _REJECT_REPEAT_S:
                pass   # Drop-Puls desselben Abweisens
            elif self.is_ringing:
                reject = True
            else:
                self.log("Drop-Taste gedrückt (ohne Funktion)")
        if reject:
            self._last_reject = now
        return reject

    def _handle_volume(self, payload: bytes):
        changes = self._consumer.changes(payload)
        now = self._clock()
        for key, text, signal in (("volume_up", "Lauter", self.volume_up_pressed),
                                  ("volume_down", "Leiser", self.volume_down_pressed)):
            if not changes.get(key):
                continue
            last = self._volume_pressed_at.get(key)
            self._volume_pressed_at[key] = now
            if last is not None and now - last < _VOLUME_REPEAT_S:
                continue   # Wiederholungspuls derselben Salve
            self.log(f"{text}-Taste gedrückt")
            signal.emit()

    def _on_battery_status(self, battery: hr.BatteryStatus):
        with self._lock:
            old, self.battery = self.battery, battery
        if old is None or (old.level, old.charging, old.low) != (battery.level, battery.charging, battery.low):
            self.battery_changed.emit(battery.level, battery.charging, battery.low)

    # ------------------------------------------------------------------
    # Anrufzustand
    # ------------------------------------------------------------------
    def _set_hook(self, off_hook: bool):
        """Hook-Zustand übernehmen. Aufruf mit _lock."""
        self.is_off_hook = off_hook
        if off_hook:
            self.is_ringing = False
        else:
            self.is_muted = False

    def _on_device_hook(self, off_hook: bool, source: str):
        """Gerät meldet Off-/On-Hook-Wunsch. Nur Abweichungen vom Host-Zustand zählen."""
        with self._lock:
            if off_hook == self.is_off_hook:
                return   # Echo unseres eigenen Befehls
            ringing = self.is_ringing
            self._set_hook(off_hook)

        if off_hook:
            self.log(f"{source}: Off-Hook ({'Anruf annehmen' if ringing else 'Leitung öffnen'})")
            self.hook_off_pressed.emit()
        else:
            self.log(f"{source}: On-Hook (Auflegen)")
            self.hook_on_pressed.emit()
        # Bestätigen, damit Gerät und App synchron bleiben
        self._sync_state_to_device()

    def _on_dock_changed(self, undocked: bool):
        """Basis meldet Entnahme/Zurücklegen: wirkt beim Klingeln bzw. im Gespräch wie der Hook Switch."""
        with self._lock:
            if self.is_undocked == undocked:
                return
            self.is_undocked = undocked
            ringing, off_hook = self.is_ringing, self.is_off_hook

        self.log(f"Cradle: Headset {'entnommen (Undocked)' if undocked else 'eingesetzt (Docked)'}")
        self.cradle_changed.emit(undocked)
        if undocked and ringing:
            self._on_device_hook(True, "Entnahme aus Basis")
        elif not undocked and off_hook:
            self._on_device_hook(False, "Zurücklegen in Basis")

    def _output_state(self) -> dict:
        """LED- und Ringer-Bits für das Gerät. Aufruf mit _lock."""
        return {
            "off_hook": self.is_off_hook,
            "mute": self.is_muted and self.is_off_hook,
            "ring": self.is_ringing,
            "ringer": self.is_ringing and self.ring_with_sound,
        }

    def _sync_state_to_device(self):
        with self._lock:
            state = self._output_state()
        for ch in self._output_channels():
            payload = bytearray(ch.out_length)
            for name, loc in ch.outputs.items():
                hr.set_bit(payload, loc.bit, state.get(name, False))
            report = bytes([ch.out_report_id]) + bytes(payload)
            self._write(ch.out_endpoint, report, f"Fehler beim Schreiben ({ch.name}, {report.hex(' ')})")

    def _write(self, ep: HidEndpoint, report: bytes, error_text: str) -> bool:
        try:
            with ep.write_lock:
                ep.dev.write(report)
            return True
        except Exception as ex:
            self.log(f"{error_text}: {ex}")
            return False

    def call_state(self) -> tuple:
        """Anrufzustand (klingelt, mit Ton, Off-Hook, stumm), z.B. für eine Wiederverbindung."""
        with self._lock:
            return self.is_ringing, self.ring_with_sound, self.is_off_hook, self.is_muted

    def restore_call_state(self, state: tuple):
        ringing, with_sound, off_hook, muted = state
        with self._lock:
            self._set_hook(off_hook)
            self.is_ringing, self.ring_with_sound, self.is_muted = ringing, with_sound, muted
        self._sync_state_to_device()

    # ------------------------------------------------------------------
    # Öffentliche API (vom Softphone aufgerufen)
    # ------------------------------------------------------------------
    def set_ringing(self, ringing: bool, with_sound: bool = True):
        with self._lock:
            if (self.is_ringing, self.ring_with_sound) == (ringing, with_sound):
                return
            self.is_ringing, self.ring_with_sound = ringing, with_sound
        self.log(f"SetRinger: {ringing} (sound={with_sound})")
        self._sync_state_to_device()

    def set_off_hook(self, off_hook: bool):
        with self._lock:
            if self.is_off_hook == off_hook:
                return
            self._set_hook(off_hook)
        self.log(f"Hook --> {'Off-Hook' if off_hook else 'On-Hook'}")
        self._sync_state_to_device()

    def set_muted(self, muted: bool):
        with self._lock:
            if self.is_muted == muted:
                return
            self.is_muted = muted
        self.log(f"Mute LED --> {muted}")
        self._sync_state_to_device()


class JabraHeadset(Headset):
    """Jabra PRO 935 und Evolve2 40.

    - Telefonie läuft wahlweise über den Standard-Kanal (Usage Page 0x0B, Report 2) oder den
      GN-Kanal (Usage Page 0xFF30, Report 4). Welcher aktiv ist, bestimmt der Feature-Report 4
      (GN Telephony Control, Bit 0: 0 = STD_HID, 1 = GN_HID).
    - Dock-Status kommt über GN-Protokoll-Events (Report 5) und wirkt wie der Hook Switch:
      entnehmen während des Klingelns = annehmen, zurücklegen = auflegen.
    - Akkustand kommt ebenfalls über Report 5 (Klasse 0x12, Opcode 0x02): periodisch von der
      Basis und auf Abfrage (request_battery).
    - Evolve2 40: Das Headset hat keine Basis (kein Dock-Status). Der Mikrofonarm hat keinen
      eigenen Positions-Status: jede Bewegung (hoch wie runter) kommt als Mute-Puls (Phone Mute)
      im Telefonie-Report, in STD_HID wie in GN_HID, und nur während eines Gesprächs (Off-Hook).
      Die Richtung steht nicht im Event, deshalb wird der Puls wie eine Mute-Taste behandelt.
      Der Mute-Zustand des Headsets selbst (Kabel-LED) ist per HID weder les- noch setzbar und
      wird bewusst nicht gespiegelt. Beim Klingeln kommt die erste Armbewegung als Hook-Event.
    """

    def __init__(self, endpoints: list[HidEndpoint] = (), name: str | None = None, log_raw: bool = True,
                 hid_mode: str = HID_MODE_KEEP):
        super().__init__(endpoints, name, log_raw)
        self.hid_mode = hid_mode
        self._gn = self._find_channel("GN", _GN_INPUTS, _GN_OUTPUTS)
        self._gn_mode: bool | None = None     # None = unbekannt
        self._gnp_in = self._endpoint_for(KIND_INPUT, hr.GNP_REPORT_ID, hr.PAGE_GN_VENDOR)
        self._gnp_out = self._endpoint_for(KIND_OUTPUT, hr.GNP_REPORT_ID, hr.PAGE_GN_VENDOR)
        self._gnp_seq = 0

    def _telephony_channels(self) -> list[Channel]:
        return [self._std, self._gn]

    def _output_channels(self) -> list[Channel]:
        if self._gn_mode is True and self._gn.has_output:
            return [self._gn]
        if self._gn_mode is False and self._std.has_output:
            return [self._std]
        return super()._output_channels()

    def start(self, start_threads: bool = True):
        self._init_hid_mode()
        super().start(start_threads)
        # Akkustand nicht erst mit dem nächsten periodischen Status-Event abwarten
        self.request_battery()

    # ------------------------------------------------------------------
    # STD_HID / GN_HID
    # ------------------------------------------------------------------
    def _mode_feature(self):
        for ep in self.endpoints:
            loc = ep.descriptor.find(KIND_FEATURE, *_GN_MODE_FEATURE)
            if loc is not None:
                return ep, loc
        return None, None

    def _read_gn_mode(self) -> bool | None:
        ep, loc = self._mode_feature()
        if ep is None:
            return None
        length = ep.descriptor.report_length(KIND_FEATURE, loc.report_id)
        try:
            with ep.write_lock:
                data = ep.dev.get_feature_report(loc.report_id, length + 1)
        except Exception as ex:
            self.log(f"HID-Modus konnte nicht gelesen werden: {ex}")
            return None
        if not data:
            return None
        payload = bytes(data[1:]) if data[0] == loc.report_id else bytes(data)
        return hr.get_bit(payload, loc.bit)

    def _write_gn_mode(self, gn: bool) -> bool:
        ep, loc = self._mode_feature()
        payload = bytearray(ep.descriptor.report_length(KIND_FEATURE, loc.report_id))
        hr.set_bit(payload, loc.bit, gn)
        try:
            with ep.write_lock:
                ep.dev.send_feature_report(bytes([loc.report_id]) + bytes(payload))
            return True
        except Exception as ex:
            self.log(f"HID-Modus konnte nicht gesetzt werden: {ex}")
            return False

    def _init_hid_mode(self):
        # Nicht jedes Jabra-Gerät hat den GN-Telephony-Control-Feature-Report
        if self.hid_mode in (HID_MODE_STD, HID_MODE_GN) and self._mode_feature()[0] is not None:
            want_gn = self.hid_mode == HID_MODE_GN
            if self._write_gn_mode(want_gn):
                self.log(f"HID-Modus gesetzt: {'GN_HID' if want_gn else 'STD_HID'}")
        self._gn_mode = self._read_gn_mode()
        mode_name = {None: "unbekannt", False: "STD_HID", True: "GN_HID"}[self._gn_mode]
        self.log(f"HID-Modus des Geräts: {mode_name}")
        if self._gn_mode is True and self.hid_mode != HID_MODE_GN:
            # GN_HID setzt i.d.R. Jabra Direct/libjabra. In diesem Modus meldet die Basis
            # Tasten (Mute, Multifunktion) nicht per HID, nur noch Zustände.
            self.log("WARNUNG: Headset steht im GN_HID-Modus - Tasten werden so nicht gemeldet. "
                     "Läuft Jabra Direct oder ein anderes Jabra-Programm? Bitte beenden.")

    # ------------------------------------------------------------------
    # Reports
    # ------------------------------------------------------------------
    def _handle_telephony(self, ch: Channel, payload: bytes):
        if self._gn_mode is None:
            # Modus aus dem tatsächlich genutzten Kanal ableiten
            self._gn_mode = ch is self._gn
            self.log(f"HID-Modus aus Eingangsdaten erkannt: {ch.name}")
        super()._handle_telephony(ch, payload)

    def _handle_vendor_report(self, data: bytes):
        if data[0] != hr.GNP_REPORT_ID or self._gnp_in is None:
            return
        frame = hr.parse_gnp_frame(data)
        if frame is None:
            return
        if self.log_raw and frame.class_id != hr.GNP_CLASS_STATUS:
            self.log(frame.describe())
        undocked = hr.decode_dock_event(frame)
        if undocked is not None:
            self._on_dock_changed(undocked)
            return
        battery = hr.decode_battery_status(frame)
        if battery is not None:
            self._on_battery_status(battery)

    def request_battery(self) -> bool:
        """Fragt den Akkustand aktiv ab (GNP-Query). Die Antwort kommt asynchron
        über den Lese-Thread und wird per battery_changed gemeldet."""
        if self._gnp_out is None:
            return False
        self._gnp_seq = (self._gnp_seq + 1) & 0xFF
        report = hr.build_battery_query(self._gnp_seq)
        return self._write(self._gnp_out, report, f"Akku-Abfrage fehlgeschlagen ({report[:7].hex(' ')})")


class EposHeadset(Headset):
    """EPOS IMPACT 5000 (Dongle IMPACT D1).

    - Telefonie nur über den Standard-Kanal. Abweisen (Button 7) ist ein Array-Feld.
    - Langer Druck auf die Verbindungstaste beim Klingeln sendet Button 7 und kurz danach einen
      Drop-Puls (siehe Headset._is_reject).
    - Mute wird erst mute_settle_s nach Off-Hook gesendet (siehe _EPOS_MUTE_SETTLE_S).
    - Akkustand kommt über Report 0x58 als Antwort auf request_battery: beim Verbinden und danach
      alle _EPOS_BATTERY_POLL_S. Von selbst sendet der Dongle nichts. request_battery sendet die
      Akku-Abfrage und das Abfragepaar von EPOS Connect; darauf folgt die Statusmeldung
      (63 f0 4f f8 04) mit Akkustand und Ladeschale. Die Akku-Antwort selbst hat kein Lade-Flag,
      dort gilt das aus der letzten Statusmeldung.
      Beim Einsetzen und Entnehmen meldet sich der Dongle neu an, danach wird erneut abgefragt.
    """

    def __init__(self, endpoints: list[HidEndpoint] = (), name: str | None = None, log_raw: bool = True):
        super().__init__(endpoints, name, log_raw)
        self.mute_settle_s = _EPOS_MUTE_SETTLE_S
        self._off_hook_at: float | None = None   # Zeitpunkt des letzten Wechsels auf Off-Hook
        self._mute_timer = None
        self._status_out = self._endpoint_for(KIND_OUTPUT, hr.EPOS_REPORT_ID, hr.PAGE_EPOS_STATUS)
        self._battery_requested = False   # eigene Akku-Abfrage wartet auf Antwort
        self._battery_timer = None
        self.battery_poll_s = _EPOS_BATTERY_POLL_S
        self.battery_retry_s = _EPOS_BATTERY_RETRY_S

    def start(self, start_threads: bool = True):
        super().start(start_threads)
        if self._status_out is not None:
            self._on_battery_timer()

    def request_battery(self) -> bool:
        """Fragt den Akkustand aktiv ab. Die Antwort kommt über den Lese-Thread und wird per
        battery_changed gemeldet."""
        if self._status_out is None:
            return False
        self._battery_requested = True
        for name in _EPOS_BATTERY_QUERIES:
            report = hr.build_epos_query(name)
            if not self._write(self._status_out, report, f"Akku-Abfrage fehlgeschlagen ({report[:18].hex(' ')})"):
                return False
        return True

    def _on_battery_timer(self):
        if not self._running:
            return
        self.request_battery()
        self._schedule_battery(self.battery_poll_s)

    def _schedule_battery(self, delay: float):
        """Nächste Akku-Abfrage in delay s (ersetzt eine schon geplante)."""
        with self._lock:
            if self._battery_timer is not None:
                self._battery_timer.cancel()
                self._battery_timer = None
            if self._running:
                self._battery_timer = self._call_later(delay, self._on_battery_timer)

    def close(self):
        with self._lock:
            self._running = False   # kein neuer Akku-Timer mehr
            timers = [self._mute_timer, self._battery_timer]
            self._mute_timer = self._battery_timer = None
        for timer in timers:
            if timer is not None:
                timer.cancel()
        super().close()

    def _handle_vendor_report(self, data: bytes):
        if data[0] != hr.EPOS_REPORT_ID:
            return
        battery = hr.decode_epos_battery(data)
        if battery is None and self._battery_requested and hr.is_epos_battery_reply(data):
            self._battery_requested = False
            battery = hr.decode_epos_battery_reply(data)
            if battery is None:
                # Akkustand unbekannt (Headset nach dem Neuanmelden noch nicht verbunden): bald erneut fragen
                self._schedule_battery(self.battery_retry_s)
            elif self.battery is not None:
                # Die Antwort hat kein Lade-Flag: das aus der letzten Statusmeldung behalten
                battery = hr.BatteryStatus(level=battery.level, charging=self.battery.charging,
                                           low=battery.low, flags=battery.flags)
        if battery is not None:
            self._on_battery_status(battery)

    def _set_hook(self, off_hook: bool):
        super()._set_hook(off_hook)
        if off_hook:
            self._off_hook_at = self._clock()

    def _output_state(self) -> dict:
        state = super()._output_state()
        if state["mute"] and self._off_hook_at is not None:
            wait = self._off_hook_at + self.mute_settle_s - self._clock()
            if wait > 0:
                state["mute"] = False
                self._schedule_mute(wait)
        return state

    def _schedule_mute(self, delay: float):
        """Mute nachreichen, sobald das Headset Off-Hook übernommen hat. Aufruf mit _lock."""
        if self._mute_timer is not None:
            return
        self._mute_timer = self._call_later(delay, self._on_mute_timer)
        self.log(f"Mute wird in {delay:.1f} s gesendet (Headset übernimmt Off-Hook)")

    def _on_mute_timer(self):
        with self._lock:
            self._mute_timer = None
        if self._running:
            self._sync_state_to_device()

    def _call_later(self, delay: float, func):
        timer = threading.Timer(delay, func)
        timer.daemon = True
        timer.start()
        return timer


class HeadsetManager(HeadsetSignals):
    """Sucht das Headset, erzeugt die passende Headset-Klasse und reicht deren Signale weiter.

    Ist kein Headset verbunden, ist headset ein Headset ohne Endpunkte, das sich den
    Anrufzustand merkt.

    connection_changed meldet jeden Wechsel des Headsets, auch das kurze Trennen und
    Wiederverbinden (EPOS meldet sich beim Entnehmen und Einsetzen neu an). Nach dem Verbinden
    sind Akku- und Dock-Zustand unbekannt, bis das neue Headset sie meldet.
    """
    connection_changed = Signal(bool, str)   # verbunden, Name des Headsets ("" wenn getrennt)

    def __init__(self, parent=None, hid_mode: str = HID_MODE_KEEP, log_raw: bool = True):
        super().__init__(parent)
        self.hid_mode = hid_mode
        self.log_raw = log_raw
        self._connection: tuple | None = None   # zuletzt gemeldet: (verbunden, Name)
        self.headset = Headset(log_raw=log_raw)
        self.attach(self.headset)

    def attach(self, headset: Headset, start_threads: bool = True):
        """Headset übernehmen, seine Signale weiterreichen und es starten (auch für Tests mit Fake-Geräten)."""
        self.headset = headset
        for name in self.SIGNAL_NAMES:
            getattr(headset, name).connect(getattr(self, name))
        if headset.endpoints:
            headset.start(start_threads)
        connection = (bool(headset.endpoints), headset.name or "")
        if connection != self._connection:
            self._connection = connection
            self.connection_changed.emit(*connection)

    def get_headset_name(self) -> str | None:
        """Name des aktuell verbundenen Headsets, None wenn keines verbunden ist."""
        return self.headset.name

    def connect_device(self) -> bool:
        if hid is None:
            self.log("Kein 🎧 Treiber (hidapi) verfügbar")
            return False

        self.stop()

        lib_name = str(getattr(getattr(hid, "hidapi", None), "_name", ""))
        if "libusb" in lib_name:
            self.log("WARNUNG: hidapi nutzt das libusb-Backend. Bitte libhidapi-hidraw installieren, "
                     "sonst wird der Kernel-Treiber vom Headset gelöst.")

        try:
            devices = select_headset(hid.enumerate(), self.log)
        except Exception as ex:
            self.log(f"Fehler bei HID-Enumeration: {ex}")
            devices = []

        endpoints = open_hid_endpoints(devices, self.log)
        if not endpoints:
            self.log("Kein 🎧 gefunden")
            return False

        vendor_id, product_id = devices[0].get("vendor_id"), devices[0].get("product_id")
        fallback_name = device_name(devices[0])
        if (vendor_id, product_id) not in SUPPORTED_DEVICES:
            self.log(f"🎧 {vendor_id:04x}:{product_id:04x} ist kein getestetes Modell - "
                     "nur genormte Telefonie-Funktionen (USB-HID)")
        try:
            prod_name = endpoints[0].dev.product or fallback_name
            mfr_name = endpoints[0].dev.manufacturer or "unbekannt"
        except Exception:
            prod_name, mfr_name = fallback_name, "unbekannt"

        self.attach(create_headset(vendor_id, endpoints, prod_name, self.hid_mode, self.log_raw))
        self.log(f"🎧 verbunden: {mfr_name} - {prod_name} ({len(endpoints)} HID-Knoten)")
        return True

    def reconnect(self) -> bool:
        """Verbindet das Headset neu und stellt den zuletzt gesetzten Anrufzustand wieder her."""
        state = self.headset.call_state()
        connected = self.connect_device()
        self.headset.restore_call_state(state)
        return connected

    def is_connected(self) -> bool:
        return self.headset.is_connected()

    def stop(self):
        self.headset.close()
        self.attach(Headset(log_raw=self.log_raw))

    def set_ringing(self, ringing: bool, with_sound: bool = True):
        self.headset.set_ringing(ringing, with_sound)

    def set_off_hook(self, off_hook: bool):
        self.headset.set_off_hook(off_hook)

    def set_muted(self, muted: bool):
        self.headset.set_muted(muted)
