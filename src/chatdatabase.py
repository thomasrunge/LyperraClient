# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import re
import sqlite3
from sqlcipher3 import dbapi2 as sqlite
from dataclasses import dataclass
from pathlib import Path
from time import time


@dataclass
class StoredMessage:
    id: int
    jid: str
    display_name: str | None
    text: str
    timestamp: int
    is_own: bool


class ChatDatabase:

    def __init__(self, db_path: str | Path = "chat_history.sqlite3", on_log = None):
        self._on_log = on_log
        self.db_path = str(db_path)
        self._init_schema()

    def on_log(self, msg) -> None:
        if self._on_log:
            self._on_log("CHATDATABASE", msg)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                         CREATE TABLE IF NOT EXISTS messages
                         (
                             id           INTEGER PRIMARY KEY AUTOINCREMENT,
                             jid          TEXT    NOT NULL,
                             display_name TEXT,
                             message_text TEXT    NOT NULL,
                             timestamp    INTEGER NOT NULL,
                             is_own       INTEGER NOT NULL DEFAULT 0,
                             external_id  TEXT
                         )
                         """)
            # Unique-Index verhindert doppelte Imports
            conn.execute("""
                         CREATE UNIQUE INDEX IF NOT EXISTS idx_messages_external_id
                             ON messages (external_id)
                             WHERE external_id IS NOT NULL
                         """)
            conn.execute("""
                         CREATE INDEX IF NOT EXISTS idx_messages_jid_ts
                             ON messages (jid, timestamp)
                         """)

    def list_contacts(self) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT distinct(jid) FROM messages ORDER BY 1").fetchall()
            return [r[0] for r in rows]

    def add_message(
            self,
            jid: str,
            message_text: str,
            is_own: bool,
            timestamp: int | None = None,
            display_name: str | None = None,
            external_id: str | None = None,
    ) -> int | None:
        ts = timestamp if timestamp is not None else int(time())

        with self._connect() as conn:
            cursor = conn.execute("""
                                  INSERT OR IGNORE INTO messages (jid, display_name, message_text, timestamp, is_own, external_id)
                                  VALUES (?, ?, ?, ?, ?, ?)
                                  """, (jid, display_name, message_text, ts, int(is_own), external_id))

            return cursor.lastrowid if cursor.rowcount > 0 else None

    def get_message(self, message_id: int) -> StoredMessage:
        query = """
            SELECT id, jid, display_name, message_text, timestamp, is_own
            FROM messages m
            WHERE id = ?
        """
        with self._connect() as conn:
            row = conn.execute(query, message_id).fetchone()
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
            FROM messages m
            WHERE jid = ?
            ORDER BY timestamp ASC
        """
        params: list = [jid]
        if limit is not None:
            query += " LIMIT ? OFFSET ?"
            params += [limit, offset]

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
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
        with self._connect() as conn:
            conn.execute("DELETE FROM messages WHERE jid = ?", (jid,))

    def close(self) -> None:
        pass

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

    def check_passwords(self, passwordcandidates: list[str], chathistory: Path) -> str | None:
        for key in passwordcandidates:
            with sqlite.connect(str(chathistory)) as con:
                try:
                    con.execute("PRAGMA cipher_log_level = NONE")
                    con.execute(f"PRAGMA key = '{key}'")
                    con.execute("SELECT count(*) FROM sqlite_master")
                    return key
                except sqlite.DatabaseError:
                    pass

    def import_chat_history(self, jabber_jid: str, password: str) -> str | None:
        chathistory = self.get_chat_history_file(jabber_jid)
        if not chathistory:
            return "Keine Chat-Datei zum Importieren gefunden."

        self.on_log(f"Checking chat history in {chathistory}.")

        passwordcandidates = None
        if not password:
            passwordcandidates = self.get_chat_history_password_candidates()

        if not password and not passwordcandidates:
            return "Kein Passwort für Chat-Verlauf vorhanden."

        if passwordcandidates:
            password = self.check_passwords(passwordcandidates, chathistory)

        if not password:
            return "Kein Passwort für Chat-Verlauf gefunden."

        with sqlite.connect(str(chathistory)) as con:
            con.execute(f"PRAGMA key = '{password}'")
            con.row_factory = sqlite.Row

            rows = con.execute("""
                SELECT
                    peerJabberId, messageText, outbound, timestamp, displayName, packetId
                FROM messages
                ORDER BY peerJabberId, timestamp ASC
            """).fetchall()

            for row in rows:
                self.add_message(
                    jid=row["peerJabberId"],
                    message_text=row["messageText"],
                    is_own=row["outbound"],
                    timestamp=row["timestamp"],
                    display_name=row["displayName"],
                    external_id=row["packetId"],
                )
            return f"Nachrichten importiert: {len(rows)}"
