# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""
HID-Report-Deskriptor-Parser und Hilfsfunktionen für Jabra-Headsets.

Die Bitpositionen werden zur Laufzeit aus dem Report-Deskriptor ermittelt statt
fest codiert. Jabra markiert Hook Switch und Phone Mute im Deskriptor als
"Constant" (81 23 / 81 07); diese Felder werden deshalb NICHT verworfen.

Zusätzlich gibt es einen Parser für Jabra-GN-Protokoll-Frames (Report 0x05),
Aufbau laut jabridge (Apache-2.0):
    [0x05, Ziel, Quelle, Sequenz, Typ<<6 | Länge, Klasse, Opcode, Daten ...]
Länge zählt ab Byte 1 (Header 6 Bytes + Daten).
"""

from dataclasses import dataclass, field


KIND_INPUT = "input"
KIND_OUTPUT = "output"
KIND_FEATURE = "feature"

_MAIN_KINDS = {8: KIND_INPUT, 9: KIND_OUTPUT, 11: KIND_FEATURE}

# Usage Pages
PAGE_LED = 0x08
PAGE_BUTTON = 0x09
PAGE_TELEPHONY = 0x0B
PAGE_CONSUMER = 0x0C
PAGE_GN_VENDOR = 0xFF00
PAGE_GN_TELEPHONY = 0xFF30
PAGE_GN_LED = 0xFF40
PAGE_EPOS_TELEPHONY = 0xFF13     # EPOS IMPACT D1, Collection 0xFFFF (Report 4/5)
PAGE_EPOS_LED = 0xFF95

USAGE_NAMES = {
    (PAGE_TELEPHONY, 0x05): "Headset",
    (PAGE_TELEPHONY, 0x20): "Hook Switch",
    (PAGE_TELEPHONY, 0x21): "Flash",
    (PAGE_TELEPHONY, 0x24): "Redial",
    (PAGE_TELEPHONY, 0x26): "Drop",
    (PAGE_TELEPHONY, 0x2A): "Line",
    (PAGE_TELEPHONY, 0x2F): "Phone Mute",
    (PAGE_TELEPHONY, 0x97): "Line Busy Tone",
    (PAGE_TELEPHONY, 0x9E): "Ringer",
    (PAGE_BUTTON, 0x01): "Button 1",
    (PAGE_BUTTON, 0x07): "Button 7 (Reject Call)",
    (PAGE_LED, 0x09): "LED Mute",
    (PAGE_LED, 0x17): "LED Off-Hook",
    (PAGE_LED, 0x18): "LED Ring",
    (PAGE_LED, 0x20): "LED Hold",
    (PAGE_LED, 0x21): "LED Microphone",
    (PAGE_LED, 0x2A): "LED Online",
    (PAGE_CONSUMER, 0xE2): "Mute",
    (PAGE_CONSUMER, 0xE9): "Volume Up",
    (PAGE_CONSUMER, 0xEA): "Volume Down",
    (PAGE_GN_VENDOR, 0x01): "GN Protocol Data",
    (PAGE_GN_TELEPHONY, 0x20): "GN Hook Switch",
    (PAGE_GN_TELEPHONY, 0x21): "GN Flash",
    (PAGE_GN_TELEPHONY, 0x24): "GN Redial",
    (PAGE_GN_TELEPHONY, 0x2A): "GN Line",
    (PAGE_GN_TELEPHONY, 0x2F): "GN Phone Mute",
    (PAGE_GN_TELEPHONY, 0x97): "GN Line Busy Tone",
    (PAGE_GN_TELEPHONY, 0x9E): "GN Ringer",
    (PAGE_GN_TELEPHONY, 0xFFFB): "GN Pseudo Off-Hook",
    (PAGE_GN_TELEPHONY, 0xFFFD): "GN Reject Call",
    (PAGE_GN_TELEPHONY, 0xFFFF): "GN Telephony Control (HID-Modus)",
    (PAGE_GN_LED, 0x09): "GN LED Mute",
    (PAGE_GN_LED, 0x17): "GN LED Off-Hook",
    (PAGE_GN_LED, 0x18): "GN LED Ring",
    (PAGE_GN_LED, 0x20): "GN LED Hold",
    (PAGE_GN_LED, 0x21): "GN LED Microphone",
    (PAGE_GN_LED, 0x2A): "GN LED Online",
    (PAGE_GN_LED, 0xFFFB): "GN LED Pseudo Off-Hook",
    (PAGE_EPOS_TELEPHONY, 0x20): "EPOS Hook Switch",
    (PAGE_EPOS_TELEPHONY, 0x21): "EPOS Flash",
    (PAGE_EPOS_TELEPHONY, 0x24): "EPOS Redial",
    (PAGE_EPOS_TELEPHONY, 0x26): "EPOS Drop",
    (PAGE_EPOS_TELEPHONY, 0x2F): "EPOS Phone Mute",
    (PAGE_EPOS_TELEPHONY, 0x9E): "EPOS Ringer",
    (PAGE_EPOS_LED, 0x09): "EPOS LED Mute",
    (PAGE_EPOS_LED, 0x17): "EPOS LED Off-Hook",
    (PAGE_EPOS_LED, 0x18): "EPOS LED Ring",
    (PAGE_EPOS_LED, 0x20): "EPOS LED Hold",
    (PAGE_EPOS_LED, 0x21): "EPOS LED Microphone",
    (PAGE_EPOS_LED, 0x2A): "EPOS LED Online",
}


def usage_name(page: int, usage: int) -> str:
    return USAGE_NAMES.get((page, usage), f"0x{page:04x}:0x{usage:04x}")


@dataclass
class HidField:
    kind: str
    report_id: int
    bit_offset: int          # relativ zum Payload (ohne Report-ID-Byte)
    size: int
    count: int
    flags: int
    usages: list = field(default_factory=list)   # [(page, usage), ...]
    logical_min: int = 0
    logical_max: int = 0

    @property
    def is_constant(self) -> bool:
        return bool(self.flags & 0x01)

    @property
    def is_variable(self) -> bool:
        return bool(self.flags & 0x02)

    @property
    def is_relative(self) -> bool:
        return bool(self.flags & 0x04)

    @property
    def is_padding(self) -> bool:
        return not self.usages

    def flag_text(self) -> str:
        parts = ["Const" if self.is_constant else "Data",
                 "Var" if self.is_variable else "Array",
                 "Rel" if self.is_relative else "Abs"]
        return ",".join(parts)

    def array_value(self, index: int) -> int | None:
        """Wert, mit dem ein Array-Feld die Usage an Position index meldet (None = nicht darstellbar).

        Laut HID-Spezifikation gilt Wert = Logical Minimum + Index. Beginnt die Usage-Liste
        nicht mit Usage 0 ("keine Taste") und ist Logical Minimum 0, wird 0 wie bei Windows
        und den meisten Geräten als Ruhewert behandelt; die Zählung beginnt dann bei 1.
        Beispiel EPOS IMPACT D1: 1 Bit, L[0,1], [Button 7, Button 1] -> Button 7 = 1.
        """
        value = self.logical_min + index
        if self.logical_min == 0 and self.usages and self.usages[0][1] != 0:
            value += 1
        if value > self.logical_max or value >= (1 << self.size):
            return None
        return value

    def array_usage(self, value: int) -> tuple[int, int] | None:
        """Umkehrung von array_value: gemeldeter Wert -> (Page, Usage), None = Ruhewert."""
        for idx, usage in enumerate(self.usages):
            if self.array_value(idx) == value:
                return usage
        return None


@dataclass(frozen=True)
class UsageLocation:
    kind: str
    report_id: int
    bit: int                 # Bitposition im Payload (ohne Report-ID)
    relative: bool
    size: int = 1            # nur Array-Felder: Bits pro Eintrag
    count: int = 1           # nur Array-Felder: Anzahl Einträge
    array_value: int | None = None   # None = Variable-Feld (ein Bit), sonst gesuchter Array-Wert


def parse_descriptor(data: bytes) -> list[HidField]:
    """Parst einen HID-Report-Deskriptor in eine flache Feldliste (inkl. Padding)."""
    fields: list[HidField] = []
    stack: list[dict] = []
    offsets: dict[tuple[str, int], int] = {}
    g = dict(page=0, lmin=0, lmax_u=0, lmax_s=0, size=0, count=0, rid=0)
    loc = dict(usages=[], umin=None, umax=None)

    i = 0
    while i < len(data):
        b = data[i]
        if b == 0xFE:  # Long Item
            if i + 1 >= len(data):
                break
            i += 3 + data[i + 1]
            continue
        sz = (0, 1, 2, 4)[b & 3]
        typ, tag = (b >> 2) & 3, b >> 4
        raw = bytes(data[i + 1:i + 1 + sz])
        i += 1 + sz
        u = int.from_bytes(raw, "little") if sz else 0
        s = int.from_bytes(raw, "little", signed=True) if sz else 0

        def usage_of(value: int) -> tuple[int, int]:
            if sz == 4:
                return value >> 16, value & 0xFFFF
            return g["page"], value

        if typ == 1:  # Global
            if tag == 0:
                g["page"] = u
            elif tag == 1:
                g["lmin"] = s
            elif tag == 2:
                g["lmax_u"], g["lmax_s"] = u, s
            elif tag == 7:
                g["size"] = u
            elif tag == 8:
                g["rid"] = u
            elif tag == 9:
                g["count"] = u
            elif tag == 10:
                stack.append(dict(g))
            elif tag == 11 and stack:
                g = stack.pop()
        elif typ == 2:  # Local
            if tag == 0:
                loc["usages"].append(usage_of(u))
            elif tag == 1:
                loc["umin"] = usage_of(u)
            elif tag == 2:
                loc["umax"] = usage_of(u)
        elif typ == 0:  # Main
            if tag in _MAIN_KINDS:
                kind = _MAIN_KINDS[tag]
                usages = list(loc["usages"])
                if loc["umin"] is not None and loc["umax"] is not None:
                    page = loc["umin"][0]
                    usages = [(page, x) for x in range(loc["umin"][1], loc["umax"][1] + 1)]
                lmin = g["lmin"]
                f = HidField(kind=kind, report_id=g["rid"], bit_offset=0, size=g["size"],
                             count=g["count"], flags=u, usages=usages, logical_min=lmin,
                             logical_max=g["lmax_s"] if lmin < 0 else g["lmax_u"])
                key = (kind, f.report_id)
                f.bit_offset = offsets.get(key, 0)
                offsets[key] = f.bit_offset + f.size * f.count
                fields.append(f)
            loc = dict(usages=[], umin=None, umax=None)
    return fields


class HidDescriptor:
    """Lookup-Hilfe über einem geparsten Report-Deskriptor."""

    def __init__(self, raw: bytes):
        self.raw = bytes(raw or b"")
        self.fields = parse_descriptor(self.raw)
        self.uses_report_ids = any(f.report_id for f in self.fields)

    def find(self, kind: str, page: int, usage: int) -> UsageLocation | None:
        """Liefert die Position eines 1-Bit-Variable-Feldes (Taste, LED, Schalter).

        Eingänge werden zusätzlich in Array-Feldern gesucht (z.B. EPOS: Button 7 im
        Array mit Button 1); Variable-Felder haben Vorrang.
        """
        for f in self.fields:
            if f.kind != kind or f.size != 1 or not f.is_variable:
                continue
            for idx, (p, us) in enumerate(f.usages[:f.count]):
                if p == page and us == usage:
                    return UsageLocation(kind, f.report_id, f.bit_offset + idx, f.is_relative)
        if kind != KIND_INPUT:
            return None
        for f in self.fields:
            if f.kind != kind or f.is_variable or f.is_constant or not f.size:
                continue
            for idx, (p, us) in enumerate(f.usages):
                if p == page and us == usage:
                    value = f.array_value(idx)
                    if value is not None:
                        return UsageLocation(kind, f.report_id, f.bit_offset, f.is_relative,
                                             size=f.size, count=f.count, array_value=value)
        return None

    def report_ids(self, kind: str) -> set[int]:
        return {f.report_id for f in self.fields if f.kind == kind}

    def report_length(self, kind: str, report_id: int) -> int:
        """Payload-Länge in Bytes (ohne Report-ID-Byte)."""
        bits = sum(f.size * f.count for f in self.fields if f.kind == kind and f.report_id == report_id)
        return (bits + 7) // 8

    def has_usage_page(self, page: int) -> bool:
        return any(p == page for f in self.fields for p, _ in f.usages)


def get_bit(payload: bytes, bit: int) -> bool:
    idx = bit // 8
    if idx >= len(payload):
        return False
    return bool(payload[idx] & (1 << (bit % 8)))


def get_bits(payload: bytes, bit: int, size: int) -> int:
    """Liest size Bits ab Bitposition bit (LSB zuerst, wie im HID-Report)."""
    value = 0
    for i in range(size):
        if get_bit(payload, bit + i):
            value |= 1 << i
    return value


def is_active(payload: bytes, loc: UsageLocation) -> bool:
    """Zustand einer Usage: Bit gesetzt (Variable) bzw. Wert in einem Array-Eintrag."""
    if loc.array_value is None:
        return get_bit(payload, loc.bit)
    return any(get_bits(payload, loc.bit + i * loc.size, loc.size) == loc.array_value
               for i in range(loc.count))


def set_bit(payload: bytearray, bit: int, value: bool):
    idx = bit // 8
    if idx >= len(payload):
        return
    if value:
        payload[idx] |= 1 << (bit % 8)
    else:
        payload[idx] &= ~(1 << (bit % 8)) & 0xFF


# ---------------------------------------------------------------------------
# Jabra GN-Protokoll (Report 0x05)
# ---------------------------------------------------------------------------
GNP_REPORT_ID = 0x05

GNP_TYPE_EVENT = 0
GNP_TYPE_QUERY = 1
GNP_TYPE_COMMAND = 2
GNP_TYPE_REPLY = 3

GNP_TYPE_NAMES = {GNP_TYPE_EVENT: "event", GNP_TYPE_QUERY: "query",
                  GNP_TYPE_COMMAND: "cmd", GNP_TYPE_REPLY: "reply"}


@dataclass(frozen=True)
class GnpFrame:
    destination: int
    source: int
    sequence: int
    packet_type: int
    class_id: int
    opcode: int
    data: bytes

    @property
    def type_name(self) -> str:
        return GNP_TYPE_NAMES.get(self.packet_type, str(self.packet_type))

    def describe(self) -> str:
        return (f"GNP {self.type_name} dst=0x{self.destination:02x} src=0x{self.source:02x} "
                f"seq={self.sequence} class=0x{self.class_id:02x} op=0x{self.opcode:02x} "
                f"data=[{self.data.hex(' ')}]")


def parse_gnp_frame(report: bytes) -> GnpFrame | None:
    """Zerlegt einen Report 0x05 (inkl. Report-ID-Byte) in einen GNP-Frame."""
    if len(report) < 7 or report[0] != GNP_REPORT_ID:
        return None
    length = report[4] & 0x3F
    if length < 6 or length + 1 > len(report):
        return None
    return GnpFrame(destination=report[1], source=report[2], sequence=report[3],
                    packet_type=report[4] >> 6, class_id=report[5], opcode=report[6],
                    data=bytes(report[7:length + 1]))


# Dock-Erkennung über GNP-Events, am PRO 935 verifiziert (STD_HID und GN_HID):
#   entnommen:   05 00 01 <seq> 08 0d 02 01 0a
#   eingesetzt:  05 00 01 <seq> 08 0d 01 01 0a
# Schlüssel: (Klasse, Opcode, erstes Datenbyte oder None)
# -> True = Headset entnommen (undocked), False = Headset in Basis (docked).
GNP_DOCK_RULES: dict[tuple[int, int, int | None], bool] = {
    (0x0D, 0x01, None): False,
    (0x0D, 0x02, None): True,
}


def decode_dock_event(frame: GnpFrame, rules: dict | None = None) -> bool | None:
    """True = undocked, False = docked, None = kein Dock-Event."""
    if frame.packet_type != GNP_TYPE_EVENT:
        return None
    rules = GNP_DOCK_RULES if rules is None else rules
    first = frame.data[0] if frame.data else None
    for key in ((frame.class_id, frame.opcode, first), (frame.class_id, frame.opcode, None)):
        if key in rules:
            return rules[key]
    return None


# Akkustand (STATUS__HS_BATTERY), Aufbau nach jabridge (decodeGNPBatteryPayload).
# Am PRO 935 beobachtet (periodisch, Headset entnommen):
#   05 00 01 <seq> 0a 12 02 04 5d 10 86   -> Flags 0x04, 0x5d = 93 %
# Antwort auf build_battery_query() (am Gerät bestätigt, Quelle 0x01, gleiche Sequenz):
#   05 00 01 <seq> ca 12 02 00 64 00 00   -> Flags 0x00, 0x64 = 100 %
# Nutzdaten: Byte 0 = Flags (Bit 0 lädt, Bit 1 Akku schwach, Bit 7 mehrere Akkus),
#            Byte 1 = Ladestand in Prozent (0-100). Restliche Bytes: Bedeutung unbekannt.
GNP_CLASS_STATUS = 0x12
GNP_OP_HS_BATTERY = 0x02
GNP_BATTERY_FLAG_CHARGING = 0x01
GNP_BATTERY_FLAG_LOW = 0x02

GNP_REPORT_LEN = 33            # Report-ID + 32 Byte (Deskriptor: Output RID 05, 8x32 Bit)
GNP_HEADER_LEN = 6             # dst, src, seq, Typ|Länge, Klasse, Opcode
GNP_DEVICE_ADDRESS = 0x01      # Quelladresse der Events des PRO 935
GNP_HOST_ADDRESS = 0x00


@dataclass(frozen=True)
class BatteryStatus:
    level: int          # Prozent 0-100
    charging: bool
    low: bool
    flags: int = 0

    def describe(self) -> str:
        extra = []
        if self.charging:
            extra.append("lädt")
        if self.low:
            extra.append("schwach")
        return f"Akku {self.level} %" + (f" ({', '.join(extra)})" if extra else "")


def decode_battery_status(frame: GnpFrame) -> BatteryStatus | None:
    """Akkustand aus einem Event oder einer Antwort (Klasse 0x12, Opcode 0x02)."""
    if frame.class_id != GNP_CLASS_STATUS or frame.opcode != GNP_OP_HS_BATTERY:
        return None
    if frame.packet_type not in (GNP_TYPE_EVENT, GNP_TYPE_REPLY):
        return None
    if len(frame.data) < 2:
        return None
    flags, level = frame.data[0], frame.data[1]
    if level > 100:
        return None
    return BatteryStatus(level=level,
                         charging=bool(flags & GNP_BATTERY_FLAG_CHARGING),
                         low=bool(flags & GNP_BATTERY_FLAG_LOW),
                         flags=flags)


def build_gnp_report(destination: int, sequence: int, packet_type: int, class_id: int,
                     opcode: int, data: bytes = b"") -> bytes:
    """Baut einen Output-Report 0x05 (inkl. Report-ID, auf GNP_REPORT_LEN aufgefüllt)."""
    length = GNP_HEADER_LEN + len(data)
    if length > 0x3F or length + 1 > GNP_REPORT_LEN:
        raise ValueError(f"GNP-Nutzdaten zu lang: {len(data)} Bytes")
    report = bytearray(GNP_REPORT_LEN)
    report[0] = GNP_REPORT_ID
    report[1] = destination & 0xFF
    report[2] = GNP_HOST_ADDRESS
    report[3] = sequence & 0xFF
    report[4] = ((packet_type & 0x03) << 6) | length
    report[5] = class_id & 0xFF
    report[6] = opcode & 0xFF
    report[7:7 + len(data)] = data
    return bytes(report)


def build_battery_query(sequence: int, destination: int = GNP_DEVICE_ADDRESS) -> bytes:
    """GNP-Abfrage des Akkustands. Antwort: Reply 0x12/0x02 mit gleicher Sequenz."""
    return build_gnp_report(destination, sequence, GNP_TYPE_QUERY, GNP_CLASS_STATUS, GNP_OP_HS_BATTERY)


# ---------------------------------------------------------------------------
# EPOS-Herstellerkanal (Collection 0xFF58, Report 0x58, 63 Byte), IMPACT D1 + IMPACT 5000 Go
# ---------------------------------------------------------------------------
# Periodische Frames (~1/s), Aufbau nur beobachtet: 58 10 00 <Länge?> <xx> 01 00 <4 Byte> <n> ...
# Byte 4 (<xx>) wechselt ohne erkennbares Muster.
# Akkustand (Wert mit EPOS Connect abgeglichen, 0x4b = 75 %):
#   58 10 00 0d 23 01 00 63 f0 4f f8 04 00 01 4b 01 00   -> Byte 14 = Prozent
# Bevor das Headset mit dem Dongle verbunden ist, kommt derselbe Frame mit Byte 14/15 = 00
# (kein gültiger Ladestand, nicht 0 %).
# Byte 15: wechselt zwischen 00 und 01 (vor dem Einsetzen 00, in der Schale und danach 01),
# Bedeutung offen, daher nicht ausgewertet.
# Byte 16 = 01, solange das Headset in der Ladeschale steckt, 00 nach dem Entnehmen (ohne EPOS
# Connect bestätigt, Mitschnitt 02.11.2026). Ob es "lädt" oder nur "eingesetzt" bedeutet, ist offen;
# gemeldet wird es als "lädt".
# Einsetzen (und teils auch Entnehmen) meldet den Dongle (in der Ladeschale) bei Windows ab und neu an.
# "Akku schwach" ist noch unbekannt.
PAGE_EPOS_STATUS = 0xFF58
EPOS_REPORT_ID = 0x58
EPOS_REPORT_LEN = 64      # inkl. Report-ID
EPOS_CMD_STATUS = bytes.fromhex("63 f0 4f f8")

# Abfragen (Output-Report 0x58), per USBPcap von EPOS Connect mitgeschnitten (02.11.2026):
#   58 10 00 <Länge> 00 00 00 66 f0 01 00 5d 00 <n> 00 <n Befehlsbytes>, mit EE auf 64 Byte aufgefüllt
#   <Länge> = Bytes ab Byte 4 bis zum letzten Befehlsbyte (11 + n). Keine Sequenznummer, kein
#   Handshake: Byte 4 ist in allen Anfragen 00, der Dongle antwortet ohne weitere Vorbereitung.
# Antwort: 58 10 00 <Länge> <xx> 01 00 67 f0 <Befehl[0]> 00 <Datenlänge> 00 <Daten>
#   Der übrige Befehl steht nicht in der Antwort. Eine Antwort zählt deshalb nur direkt nach der
#   eigenen Abfrage.
# EPOS Connect fragt beim Start einmal "fc 3a 00" (Akku) und dann jede Sekunde "fc 4d 00" + "fc 38 00";
# auf das Paar folgt ~0,5 s später die Akku-Statusmeldung (63 f0 4f f8 04 ...). Ohne Abfragen sendet
# der Dongle keine Statusmeldungen.
# Gesendet werden nur Abfragen aus EPOS_QUERIES (exakt so mitgeschnitten, reine Lesebefehle).
EPOS_QUERIES = {
    "battery": bytes.fromhex("fc 3a 00"),
    # Sekunden-Abfrage von EPOS Connect (Paar). Darauf folgt ~0,5 s später die Statusmeldung
    # 63 f0 4f f8 04 mit Akkustand und Ladeschale (Byte 16), siehe decode_epos_battery.
    # Antwort poll_4d: 00 00; poll_38: 01 00, bzw. 00 00 solange das Headset nicht mit dem Dongle
    # verbunden ist (Bedeutung sonst offen).
    "poll_4d": bytes.fromhex("fc 4d 00"),
    "poll_38": bytes.fromhex("fc 38 00"),
}
_EPOS_QUERY_HEADER = bytes.fromhex("66 f0 01 00 5d 00")

# Akku-Antwort auf "fc 3a 00" (Datenlänge 8):
#   58 10 00 11 <xx> 01 00 67 f0 fc 00 08 00 18 18 01 00 00 03 00 4b   -> Byte 20 = Prozent
# Byte 13..19 (18 18 01 00 00 03 00): Bedeutung offen, bleibt auch beim Einsetzen/Entnehmen gleich.
# Byte 20 = 00 nach dem Neuanmelden des Dongles (Einsetzen/Entnehmen), bis sich das Headset nach
# ~13-15 s wieder mit ihm verbunden hat: Akkustand unbekannt, nicht 0 %. Ein Lade-Flag enthält diese
# Antwort nicht; das liefert nur die Statusmeldung (Mitschnitte 02.11.2026).
# 255 = Akkustand unbekannt (laut dciadapter.dll von EPOS Connect).
EPOS_REPLY_HW_TEST = bytes.fromhex("67 f0 fc 00")


def build_epos_query(name: str) -> bytes:
    """Output-Report 0x58 mit einer Abfrage aus EPOS_QUERIES (inkl. Report-ID, auf EPOS_REPORT_LEN aufgefüllt)."""
    command = EPOS_QUERIES[name]
    body = bytes(3) + _EPOS_QUERY_HEADER + bytes([len(command), 0]) + command
    report = bytes([EPOS_REPORT_ID, 0x10, 0, len(body)]) + body
    return report + b"\xee" * (EPOS_REPORT_LEN - len(report))


def is_epos_battery_reply(report: bytes) -> bool:
    """True, wenn der Report 0x58 die Form der Antwort auf die Abfrage "battery" hat."""
    return (len(report) >= 21 and report[0] == EPOS_REPORT_ID
            and report[7:11] == EPOS_REPLY_HW_TEST and report[11:13] == b"\x08\x00")


def decode_epos_battery_reply(report: bytes) -> BatteryStatus | None:
    """Akkustand aus der Antwort auf die Abfrage "battery" (Report 0x58 inkl. Report-ID-Byte).
    None, wenn es keine solche Antwort ist oder der Akkustand unbekannt ist (00 bzw. > 100)."""
    if not is_epos_battery_reply(report):
        return None
    level = report[20]
    if level == 0 or level > 100:
        return None
    return BatteryStatus(level=level, charging=False, low=False, flags=report[18])


def decode_epos_battery(report: bytes) -> BatteryStatus | None:
    """Akkustand aus einer EPOS-Statusmeldung (Report 0x58 inkl. Report-ID-Byte)."""
    if len(report) < 16 or report[0] != EPOS_REPORT_ID:
        return None
    if report[7:11] != EPOS_CMD_STATUS or report[11] != 4:
        return None
    level = report[14]
    if (level == 0 and report[15] == 0) or level > 100:
        return None
    flags = report[16] if len(report) > 16 else 0
    return BatteryStatus(level=level, charging=bool(flags & 0x01), low=False, flags=flags)


def decode_epos_call_state(report: bytes) -> int | None:
    """Anrufzustand des Headsets aus einem EPOS-Report 0x58 (inkl. Report-ID-Byte)."""
    if len(report) < 15 or report[0] != EPOS_REPORT_ID:
        return None
    if report[7:11] != EPOS_CMD_STATUS or report[11] != 2:
        return None
    return report[14]
