# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import re
import time
from sqlcipher3 import dbapi2 as sqlite
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Rohschlüssel: 32 Byte als 64 Hex-Zeichen
_RAW_KEY_RE = re.compile(r"[0-9a-fA-F]{64}")


@dataclass
class StoredMessage:
    id: int
    jid: str
    display_name: str | None
    text: str
    timestamp: datetime
    is_own: bool


class ChatDatabase:

    def __init__(self, db_path: Path, key: str, on_log=None):
        self._con: sqlite.Connection | None = None
        self._on_log = on_log

        sqlite.register_adapter(datetime, self._serialize_timestamp)
        sqlite.register_converter("TIMESTAMP", lambda b: self._normalize_timestamp(
            datetime.fromisoformat(b.decode().replace("Z", "+00:00"))
        ))

        if not self._is_raw_key(key):
            self.on_log("Kein gültiger Chat-Schlüssel, Chatverlauf wird nicht gespeichert.")
            return

        try:
            self._move_aside_if_foreign(db_path, key)
            if not db_path.exists():
                fd = os.open(db_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                os.close(fd)
            self._con = sqlite.connect(db_path, detect_types=sqlite.PARSE_DECLTYPES | sqlite.PARSE_COLNAMES)
            self._con.execute(self._raw_key_pragma(key))
            self._con.execute("PRAGMA foreign_keys = ON;")
            self._con.row_factory = sqlite.Row
            self._init_schema()
        except (sqlite.Error, OSError) as ex:
            self.close()
            self.on_log(f"Chat-DB nicht öffnbar, Chatverlauf wird nicht gespeichert: {ex}")

    @property
    def is_available(self) -> bool:
        return self._con is not None

    def close(self) -> None:
        if self._con is not None:
            self._con.close()
            self._con = None

    def on_log(self, msg) -> None:
        if self._on_log:
            self._on_log("CHATDATABASE", msg)

    @staticmethod
    def _normalize_timestamp(timestamp: datetime) -> datetime:
        if timestamp.tzinfo is None:
            timestamp = timestamp.astimezone()
        return timestamp.astimezone(timezone.utc)

    @classmethod
    def _serialize_timestamp(cls, timestamp: datetime) -> str:
        return cls._normalize_timestamp(timestamp).isoformat(timespec="microseconds")

    @staticmethod
    def _is_raw_key(key: str | None) -> bool:
        return bool(key) and _RAW_KEY_RE.fullmatch(key) is not None

    @staticmethod
    def _raw_key_pragma(key: str) -> str:
        return f"PRAGMA key = \"x'{key}'\""

    @staticmethod
    def _passphrase_pragma(passphrase: str) -> str:
        escaped = passphrase.replace("'", "''")
        return f"PRAGMA key = '{escaped}'"

    @staticmethod
    def _pragma_opens(path: Path, key_pragma: str) -> bool:
        con = sqlite.connect(path)
        try:
            con.execute(key_pragma)
            con.execute("SELECT count(*) FROM sqlite_master").fetchone()
            return True
        except sqlite.DatabaseError:
            return False
        finally:
            con.close()

    def _move_aside_if_foreign(self, path: Path, key: str) -> None:
        if not path.is_file() or path.stat().st_size == 0:
            return
        if self._pragma_opens(path, self._raw_key_pragma(key)):
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = path.with_name(f"{path.stem}-{stamp}{path.suffix}")
        path.rename(backup)
        self.on_log(
            f"Chat-DB passte nicht zum Schlüssel und wurde umbenannt nach {backup.name} (in {backup.parent}). "
            "Es wird eine neue Chat-DB angelegt."
        )
        time.sleep(1)

    def _db(self) -> sqlite.Connection:
        """Die offene Verbindung. Schreibzugriffe gehören in "with self._db() as con:"
        (Commit, bei Exception Rollback), Lesezugriffe brauchen kein with."""
        if self._con is None:
            raise RuntimeError("Chat-DB nicht verfügbar (kein gültiger Schlüssel)")
        return self._con

    def _init_schema(self) -> None:
        with self._db() as con:
            con.execute("""
                         CREATE TABLE IF NOT EXISTS messages
                         (
                             id           INTEGER PRIMARY KEY AUTOINCREMENT,
                             jid          TEXT    NOT NULL,
                             display_name TEXT,
                             message_text TEXT    NOT NULL,
                             timestamp    TIMESTAMP NOT NULL,
                             is_own       INTEGER NOT NULL DEFAULT 0,
                             external_id  TEXT
                         )
                         """)
            # Unique-Index verhindert doppelte Imports
            con.execute("""
                         CREATE UNIQUE INDEX IF NOT EXISTS idx_messages_external_id
                             ON messages (external_id)
                             WHERE external_id IS NOT NULL
                         """)
            con.execute("""
                         CREATE INDEX IF NOT EXISTS idx_messages_jid_ts
                             ON messages (jid, timestamp)
                         """)

    def list_contacts(self) -> list[str]:
        rows = self._db().execute("SELECT DISTINCT jid FROM messages ORDER BY display_name").fetchall()
        return [r[0] for r in rows]

    def add_message(
            self,
            jid: str,
            message_text: str,
            is_own: bool,
            timestamp: datetime | None = None,
            display_name: str | None = None,
            external_id: str | None = None,
    ) -> int | None:
        with self._db() as con:
            return self._insert_message(con, jid, message_text, is_own, timestamp, display_name, external_id)

    @staticmethod
    def _insert_message(
            con: sqlite.Connection,
            jid: str,
            message_text: str,
            is_own: bool,
            timestamp: datetime | None,
            display_name: str | None,
            external_id: str | None,
    ) -> int | None:
        ts = timestamp if timestamp is not None else datetime.now()
        cursor = con.execute("""
                              INSERT OR IGNORE INTO messages (jid, display_name, message_text, timestamp, is_own, external_id)
                              VALUES (?, ?, ?, ?, ?, ?)
                              """, (jid, display_name, message_text, ts, int(is_own), external_id))
        return cursor.lastrowid if cursor.rowcount > 0 else None

    def get_message(self, message_id: int) -> StoredMessage:
        query = """
            SELECT id, jid, display_name, message_text, timestamp, is_own
            FROM messages
            WHERE id=?
        """
        row = self._db().execute(query, (message_id,)).fetchone()
        return StoredMessage(
                    id=row["id"],
                    jid=row["jid"],
                    display_name=row["display_name"],
                    text=row["message_text"],
                    timestamp=row["timestamp"],
                    is_own=bool(row["is_own"]),
        )

    def get_messages_for_jid(
        self, jid: str, limit: int | None = None, offset: int = 0
    ) -> list[StoredMessage]:
        query = """
            SELECT id, jid, display_name, message_text, timestamp, is_own
            FROM messages
            WHERE jid=?
            ORDER BY timestamp ASC, id ASC
        """
        params: list = [jid]
        if limit is not None:
            query += " LIMIT ? OFFSET ?"
            params += [limit, offset]

        rows = self._db().execute(query, params).fetchall()
        return [
            StoredMessage(
                id=r["id"],
                jid=r["jid"],
                display_name=r["display_name"],
                text=r["message_text"],
                timestamp=r["timestamp"],
                is_own=bool(r["is_own"]),
            )
            for r in rows
        ]

    def delete_messages_for_jid(self, jid: str) -> None:
        with self._db() as con:
            con.execute("DELETE FROM messages WHERE jid=?", (jid,))

    def get_last_message_timestamp(self) -> datetime:
        row = self._db().execute(
            'SELECT MAX(timestamp) AS "timestamp [TIMESTAMP]" FROM messages'
        ).fetchone()
        return row[0] if row and row[0] is not None else datetime.min.replace(tzinfo=timezone.utc)

    def get_last_sync_timestamp(self) -> datetime:
        ts = self.get_last_message_timestamp()
        minimum = datetime.min.replace(tzinfo=timezone.utc)
        if ts > minimum + timedelta(minutes=2):
            return ts - timedelta(minutes=2)  # safety
        if ts > minimum:
            return minimum
        return ts

    def get_potential_chat_history_dirs(self) -> list[Path]:
        # first look into home directory and current working directory
        pathlist: list[Path] = [Path.cwd(), Path.home()]
        # then try to find the original chat history directory (Windows)
        appdata = os.environ.get("APPDATA")
        if not appdata:
            appdata = Path.home() / "AppData" / "Roaming"
        pathlist.append(Path(appdata) / "STARFACE GmbH" / "WinApp" / "ChatHistory")
        # and on Mac?
        return pathlist

    def get_potential_dll_dirs(self) -> list[Path]:
        pathlist: list[Path] = [Path.cwd(), Path.home()]
        pf = os.environ.get("ProgramFiles")
        if pf:
            sfdir = Path(pf) / "STARFACE" / "WinApp"
            if sfdir.is_dir():
                pathlist.append(sfdir)
        return pathlist

    def get_chat_history_file(self, jabber_jid: str) -> Path | None:
        for chatdir in self.get_potential_chat_history_dirs():
            chatpath = chatdir / f"{jabber_jid}.dat"
            if chatpath.is_file():
                return chatpath
        return None

    def get_chat_history_password_candidates(self) -> list[str] | None:
        for prgdir in self.get_potential_dll_dirs():
            dllpath = prgdir / "STARFACE.Domain.dll"
            if dllpath.is_file():
                data = dllpath.read_bytes()
                h = lambda n: rb"(?:[0-9A-Fa-f]\x00){%d}" % n
                pat = re.compile(h(8) + rb"-\x00" + (h(4) + rb"-\x00") * 3 + h(12))

                return [m.group().decode("utf-16-le") for m in pat.finditer(data)]
        return None

    def import_chat_history(self, jabber_jid: str, password: str) -> str | None:
        chathistorypath = self.get_chat_history_file(jabber_jid)
        if not chathistorypath:
            return "Keine Chat-Datei zum Importieren gefunden."

        self.on_log(f"Checking chat history in {chathistorypath}.")

        if not password:
            passwordcandidates = self.get_chat_history_password_candidates()
            if not passwordcandidates:
                return "Kein Passwort für Chat-Verlauf vorhanden."
            for password in passwordcandidates:
                if self._pragma_opens(chathistorypath, self._passphrase_pragma(password)):
                    break
            else:
                password = None

        if not password:
            return "Kein Passwort für Chat-Verlauf gefunden."

        winapp = sqlite.connect(chathistorypath)
        try:
            winapp.execute(self._passphrase_pragma(password))
            rows = winapp.execute("""
                SELECT
                    peerJabberId, messageText, outbound, timestamp, displayName, packetId
                FROM messages
                ORDER BY peerJabberId, timestamp ASC
            """).fetchall()
        except sqlite.DatabaseError as ex:
            return f"Chat-Verlauf konnte nicht gelesen werden: {ex}"
        finally:
            winapp.close()

        # Alles in einer Transaktion: schneller, und bei einem Fehler wird nichts übernommen
        with self._db() as con:
            for jid, text, outbound, ts, display_name, packet_id in rows:
                self._insert_message(
                    con,
                    jid=jid,
                    message_text=text,
                    is_own=bool(outbound),
                    timestamp=datetime.fromtimestamp(ts, tz=timezone.utc),
                    display_name=display_name,
                    external_id=packet_id,
                )
        return f"Nachrichten importiert: {len(rows)}"
