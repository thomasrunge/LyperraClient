# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import logging
import keyring
from keyring.errors import KeyringError, PasswordDeleteError
import os
from pathlib import Path
import xml.etree.ElementTree as ET

from PySide6 import QtCore


WINAPP_MAP = {
    "LoginId": "login_id",
    "NetworkHost": "server",
    "SavePassword": "save_password",
    "UseSoftPhone": "use_softphone",
    "ExternalRingtoneFile": "ringtone",
    "PlaySoundOnNewChatMessage": "chattone_active",
    "SoundFileOnNewChatMessage": "chattone",
}

class _Value:
    def __init__(self, key: str | None = None, default=None):
        self.key = key
        self.default = default

    def __set_name__(self, owner, name):
        if not self.key:
            self.key = name

    def __get__(self, obj, owner=None):
        if obj is None:
            return self
        return self._convert(obj.qsettings.value(f"{obj.prefix}/{self.key}", self.default))

    def __set__(self, obj, value):
        obj.qsettings.setValue(f"{obj.prefix}/{self.key}", value)

    def _convert(self, v):
        return v


class Str(_Value):
    def _convert(self, v):
        return "" if v is None else str(v)


class Bool(_Value):
    def _convert(self, v):
        if isinstance(v, bool):
            return v
        return str(v).lower() == "true"


class Int(_Value):
    def _convert(self, v):
        try:
            return int(v)
        except (TypeError, ValueError):
            return self.default


class Bytes(_Value):
    def _convert(self, v):
        return v if isinstance(v, (QtCore.QByteArray, bytes)) else None


class Keyring(_Value):
    def __get__(self, obj, owner=None):
        if obj is None:
            return self
        user = obj.login_id
        if not user:
            return ""
        try:
            return keyring.get_password(obj.prefix, user) or ""
        except KeyringError:
            logging.warning("no keyring available")
            return ""

    def __set__(self, obj, value):
        user = obj.login_id
        if not user:
            return
        try:
            if value:
                keyring.set_password(obj.prefix, user, value)
            else:
                keyring.delete_password(obj.prefix, user)
        except PasswordDeleteError:
            pass
        except KeyringError:
            logging.warning("Passwort konnte nicht gespeichert werden")


class LyperraSettings:
    login_id = Str()
    server = Str()
    password = Keyring()
    save_password = Bool(default=False)
    use_softphone = Bool(default=False)
    ringtone = Str()
    chattone = Str()
    chattone_active = Bool(default=False)
    audio_in = Str()
    audio_out = Str()
    audio_ring = Str()
    geometry = Bytes()
    window_state = Bytes()
    animation = Bool(default=True)
    autoaway = Int(default=5)
    autoaway_message = Str(default="Automatisch abwesend (Inaktivität)")

    def __init__(self, prefix: str = "LyperraClient"):
        self.qsettings = QtCore.QSettings()
        self.prefix = prefix

    def is_empty(self) -> bool:
        return not self.qsettings.allKeys()

    def sync(self) -> None:
        self.qsettings.sync()

    def save_widget_states(self, widgets, suffix: str = "state", getter=None) -> None:
        getter = getter or (lambda w: w.saveState())
        for w in widgets:
            self.qsettings.setValue(f"{w.objectName()}/{suffix}", getter(w))

    def restore_widget_states(self, widgets, suffix: str = "state", setter=None) -> None:
        setter = setter or (lambda w, data: w.restoreState(data))
        for w in widgets:
            v = self.qsettings.value(f"{w.objectName()}/{suffix}")
            if v:
                setter(w, v)

    def save_indexes(self, widgets) -> None:
        for w in widgets:
            self.qsettings.setValue(f"{w.objectName()}/index", w.currentIndex())

    def restore_indexes(self, widgets) -> None:
        for w in widgets:
            v = self.index_of(w)
            if v is not None:
                w.setCurrentIndex(v)

    def index_of(self, widget) -> int | None:
        v = self.qsettings.value(f"{widget.objectName()}/index")
        try:
            return int(v)
        except (TypeError, ValueError):
            return None

    def save_selected_id(self, button_group) -> None:
        self.qsettings.setValue(f"{button_group.objectName()}/selected", button_group.checkedId())

    def selected_id(self, button_group) -> int | None:
        v = self.qsettings.value(f"{button_group.objectName()}/selected")
        try:
            return int(v)
        except (TypeError, ValueError):
            return None

    def import_winapp_settings(self, tone_manager=None) -> bool:
        appdata = os.environ.get("APPDATA")
        if not appdata:
            return False

        path = Path(appdata) / "STARFACE GmbH" / "WinApp" / "settings.xml"
        if not path.is_file():
            return False

        try:
            root = ET.parse(path).getroot()
        except ET.ParseError:
            logging.warning("WinApp settings.xml not readable: %s", path)
            return False

        for xml_tag, attr in WINAPP_MAP.items():
            v = root.findtext(xml_tag)
            if not v:
                continue
            if attr == "chattone" and tone_manager is not None:
                tone_manager.copy_tones([v,])
            setattr(self, attr, v)

        self.sync()
        return True
