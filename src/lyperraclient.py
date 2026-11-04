# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import asyncio
import os
import logging
from pathlib import Path
import pjsua2 as pj
import platform
import qasync
from requests import __version__ as requestsversion
from slixmpp import __version__ as slixmppversion
from pydantic import __version__ as pydanticversion
import sys
import uuid

import MainUI
from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtMultimedia import QMediaDevices
from PySide6.QtWidgets import QApplication, QWidget, QListWidgetItem, QFileDialog, QDialog, QMenu, QMessageBox

from idlewatcher import WindowsIdleWatcher
from restclient import RestClient
from uciclient import UciClient, CallPresets, Period
from sipclient import SipClient, SipCall
from tones import ToneManager, ToneType
from logindialog import LoginDialog
from loghighlighter import LogHighlighter
from lcheckbox import LCheckBox
from functionkeywidget import FunctionKeyWidget
from addressbooktablemodel import AddressBookTableModel
from calltablemodel import CallTableModel
from chatwidget import ChatWidget
from headsetmanager import HeadsetManager, HID_MODE_STD
from lbuttondelegate import LButtonDelegate
from twolinedelegate import TwoLineDelegate
from chatmodel import LMessageModel, LMessageDelegate
from chatdatabase import ChatDatabase
from contactcompleter import ContactLineEditCompleter
from activecalls import CallManager
from uci_types import *
from rest_types import *
from restclient import AddressBook
from settings import LyperraSettings
from utils import LICENSE, keyring_available


VERSION = "0.1"


class LyperraClient(QtWidgets.QMainWindow, MainUI.Ui_LyperraClient):
    def __init__(self):
        super(self.__class__, self).__init__()

        QtCore.QCoreApplication.setOrganizationName("TRUWO")
        QtCore.QCoreApplication.setOrganizationDomain("de.truwo")
        QtCore.QCoreApplication.setApplicationName(self.__class__.__name__)

        self.setupUi(self)

        self.buttonGroup_hauptmenu.setId(self.toolButton_memyselfandi, 0)
        self.buttonGroup_hauptmenu.setId(self.toolButton_aktive_telefonate, 1)
        self.buttonGroup_hauptmenu.setId(self.toolButton_anruf, 2)
        self.buttonGroup_hauptmenu.setId(self.toolButton_chat, 3)
        self.buttonGroup_hauptmenu.setId(self.toolButton_kontakte, 4)
        self.buttonGroup_hauptmenu.setId(self.toolButton_log, 5)
        self.buttonGroup_hauptmenu.setId(self.toolButton_einstellungen, 6)
        self.buttonGroup_hauptmenu.setId(self.toolButton_about, 7)
        self.buttonGroup_hauptmenu.idClicked.connect(self.stackedWidget.setCurrentIndex)

        self.activecallmanager: CallManager | None = None
        self.uci_client: UciClient | None = None
        self.rest_client: RestClient | None = None
        self.sip_client: SipClient | None = None
        self.tone_manager = ToneManager()
        self.chattone: Path | None = None
        self.chattoneaktiv: bool = False

        self._redirect_checkboxes: dict[str, LCheckBox] = {}
        self._chat_models: dict[str, LMessageModel] = {}
        self._selected_call: CallListEntry | None = None

        self._splitters = (
            self.splitter_anrufe,
            self.splitter_chat,
            self.splitter_favoriten,
            self.splitter_kontakte,
        )
        self._tables = (self.tableView_anrufe, self.tableView_kontakte)
        self._calllist_combos = (
            self.comboBox_rufliste_sortieren,
            self.comboBox_rufliste_anrufe,
            self.comboBox_rufliste_zeitraum,
            self.comboBox_rufliste_gruppe,
        )

        self.settings = LyperraSettings(self.__class__.__name__)
        if self.settings.is_empty():
            self.settings.import_winapp_settings(self.tone_manager)

        self.login_id = self.settings.login_id
        self.server = self.settings.server
        self.password = self.settings.password

        v = self.settings.geometry
        if v:
            self.restoreGeometry(v)

        v = self.settings.window_state
        if v:
            self.restoreState(v)

        self.settings.restore_widget_states(self._splitters)
        self.settings.restore_widget_states(
            self._tables, setter=lambda w, data: w.horizontalHeader().restoreState(data)
        )

        self.settings.restore_indexes(self._calllist_combos)
        for w in self._calllist_combos:
            w.currentIndexChanged.connect(self._on_update_call_list)

        v = self.settings.index_of(self.stackedWidget)
        if v is not None:
            self.stackedWidget.setCurrentIndex(v)
            self.buttonGroup_hauptmenu.button(v).setChecked(True)
        self.stackedWidget.currentChanged.connect(self._on_stacked_changed)
        self.stackedWidget.setActive(self.settings.animation)
        self._stack_shown = []

        v = self.settings.selected_id(self.buttonGroup_kontakte)
        if v is not None:
            self.buttonGroup_kontakte.button(v).setChecked(True)
        self.buttonGroup_kontakte.idClicked.connect(self._on_update_address_list)
        self.lineEdit_kontakte_suche.valueChanged.connect(self._on_update_address_list)

        self.fill_tones()

        self.toolButton_audio_ringtone.clicked.connect(self._on_audio_ringtone_clicked)
        self.toolButton_audio_chattone.clicked.connect(self._on_audio_chattone_clicked)
        self.toolButton_audio_ring.clicked.connect(self._on_audio_ring_clicked)
        self.toolButton_audio_out.clicked.connect(self._on_audio_out_clicked)
        self.pushButton_add_ringtone.clicked.connect(self._on_add_ringtone_clicked)

        self._reset_preferences()

        self.comboBox_rufliste_sortieren.setItemData(0, OrderDirection.DESCENDING)
        self.comboBox_rufliste_sortieren.setItemData(1, OrderDirection.ASCENDING)

        self.toolButton_chat_hinzu.clicked.connect(self._on_chat_add)
        self.checkBox_dnd.checkStateChanged.connect(self._on_dnd_clicked)
        self.toolButton_verfuegbar.clicked.connect(self._on_chat_available)
        self.toolButton_abwesend.clicked.connect(self._on_chat_away)
        self.toolButton_dnd.clicked.connect(self._on_chat_dnd)
        self.toolButton_avatar.clicked.connect(self._on_avatar_clicked)
        self.pushButton_avatar_loeschen.clicked.connect(self._on_avatar_clear)
        self.buttonBox_einstellungen.button(
            self.buttonBox_einstellungen.StandardButton.Save
        ).clicked.connect(self._save_preferences)
        self.buttonBox_einstellungen.button(
            self.buttonBox_einstellungen.StandardButton.Reset
        ).clicked.connect(self._reset_preferences)
        self.comboBox_primaeres_telefon.currentTextChanged.connect(self._on_primary_phone)
        self.pushButton_log_trenner.clicked.connect(self._on_log_trenner)
        self.pushButton_log_clear.clicked.connect(self._on_log_clear)

        self.toolButton_kontakt_add.clicked.connect(self._on_contact_add)
        self.toolButton_kontakt_del.clicked.connect(self._on_contact_del)
        self.buttonBox_kontakt.button(
            QtWidgets.QDialogButtonBox.StandardButton.Save
        ).clicked.connect(self._on_contact_save)

        self.calltablemodel = CallTableModel()
        delegate = TwoLineDelegate()
        self.tableView_anrufe.setItemDelegateForColumn(0, delegate)
        self.tableView_anrufe.verticalHeader().setDefaultSectionSize(delegate.get_content_height(self.tableView_anrufe.font()))
        self.tableView_anrufe.setModel(self.calltablemodel)
        self.tableView_anrufe.selectionModel().selectionChanged.connect(self._on_call_list_clicked)
        self.calltablemodel.more_data_request.connect(self._on_extend_call_list)
        self.toolButton_add_to_contacts.clicked.connect(self._on_add_to_contacts)
        self.toolButton_rueckruf.clicked.connect(self._on_rueckruf_clicked)

        self.addressbooktablemodel = AddressBookTableModel()
        self.tableView_kontakte.setModel(self.addressbooktablemodel)
        self.addressbooktablemodel.more_data_request.connect(self._on_extend_address_list)
        delegate = LButtonDelegate(parent=self.tableView_kontakte)
        self.tableView_kontakte.setItemDelegateForColumn(3, delegate)
        delegate.buttonClicked.connect(self._on_telephone_clicked)
        self.tableView_kontakte.selectionModel().selectionChanged.connect(self._on_contact_clicked)

        delegate = LMessageDelegate(parent=self.listView_chat)
        self.listView_chat.setItemDelegateForColumn(0, delegate)
        self.container_favoriten_chat.item_selected.connect(self._on_chat_selected)

        for w in (self.toolButton_kontakt_rufnummer, self.toolButton_kontakt_nummer_mobil,
                  self.toolButton_kontakt_nummer_privat, self.toolButton_kontakt_url,
                  self.toolButton_kontakt_email):
            w.ltriggered.connect(self._on_com_clicked)

        self.lineEdit_anruf.returnPressed.connect(self._start_call)
        self.lineEdit_chat.returnPressed.connect(self._send_chat_message)
        self.redial_menu = QMenu(self.toolButton_rufliste)
        self.toolButton_rufliste.setMenu(self.redial_menu)
        self.redial_menu.aboutToShow.connect(self._create_redial_menu)

        fwfont = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont)
        fwfont.setStyleHint(QtGui.QFont.StyleHint.TypeWriter)
        self.textEdit_log.setFont(fwfont)
        self._log_highlighter = LogHighlighter(self.textEdit_log.document())
        locations = QtCore.QStandardPaths.standardLocations(
            QtCore.QStandardPaths.StandardLocation.AppDataLocation
        )
        data_dir = Path(locations[0])
        data_dir.mkdir(parents=True, exist_ok=True)
        self.chatdb = ChatDatabase(data_dir / "chat_history.sqlite3", self.on_log)
        self.pushButton_import_chat.clicked.connect(self._on_import_chat_clicked)
        self.lineEdit_chat_secretkey.setText(os.environ.get("CHAT_HISTORY_KEY", ""))
        self.checkBox_animation.checkStateChanged.connect(self._on_animation_check_state_changed)

        self.textEdit_about.setHtml(
            f"<p align='center' style='font-size: 14pt;'><b>LyperraClient Version {VERSION}</b></p>"
            "Unofficial Linux-first desktop client for STARFACE PBX: SIP calls, presence, phone book and chat - written in Python with Qt/PySide6 and PJSIP."
            "<br><br><br>"
            f"using PySide6 version {QtCore.QLibraryInfo.version().toString()}<br>"
            f"using pjsua2/PJSIP version {pj.Endpoint().libVersion().full}<br>"
            f"using slixmpp version {slixmppversion}<br>"
            f"using requests version {requestsversion}<br>"
            f"using pydantic version {pydanticversion}<br>"
            "using Google Material Symbols by Google LLC<br>"
            "<br>"
            f"<pre style='white-space: pre-wrap; font-family: monospace;'>{LICENSE}</pre>"
        )
        self.toolButton_aboutqt.clicked.connect(QApplication.aboutQt)

        self.sip_client = SipClient(self)
        self.sip_client.log.connect(self.on_log)
        self.sip_client.incoming_call.connect(lambda: self._on_headset_set_ringing(True))
        self.sip_client.call_state_changed.connect(self._on_headset_call_state)
        self._audio_combo_signals_connected = False

        self.label_battery_headset.setVisible(False)
        self.label_battery_percent.setVisible(False)
        self.label_battery_charging.setVisible(False)
        self.label_battery_alert.setVisible(False)

        self.headset = HeadsetManager(self, hid_mode=HID_MODE_STD, log_raw=False)
        self.headset.logger.connect(self.on_log)
        self.headset.hook_off_pressed.connect(self._on_headset_hook_off)
        self.headset.hook_on_pressed.connect(self._on_headset_hook_on)
        self.headset.reject_call_pressed.connect(self._on_headset_reject_call)
        self.headset.cradle_changed.connect(self._on_headset_cradle)
        self.headset.mute_pressed.connect(self._on_headset_toggle_mic)
        self.headset.volume_up_pressed.connect(self._on_headset_volume_up)
        self.headset.volume_down_pressed.connect(self._on_headset_volume_down)
        self.headset.battery_changed.connect(self._on_headset_battery)
        self.headset.connection_changed.connect(self._on_headset_connection)
        self._headset_reconnect_timer = QtCore.QTimer(self)
        self._headset_reconnect_timer.setSingleShot(True)
        self._headset_reconnect_timer.timeout.connect(self._retry_headset_connection)
        self._connect_headset()

        self._on_audio_devices_changed()
        self._media_devices = QMediaDevices(self)
        self._audio_dev_signature = self._audio_device_signature()
        self._audio_change_timer = QtCore.QTimer(self)
        self._audio_change_timer.setSingleShot(True)
        self._audio_change_timer.setInterval(500)
        self._audio_change_timer.timeout.connect(self._check_audio_devices_changed)
        self._media_devices.audioInputsChanged.connect(self._audio_change_timer.start)
        self._media_devices.audioOutputsChanged.connect(self._audio_change_timer.start)

        if sys.platform == "win32":
            self._idle_watcher = WindowsIdleWatcher(
                idle_threshold_seconds=300,
                check_interval_ms=5000,
                parent=self
            )
            self._idle_watcher.idle_changed.connect(self._on_user_idle_changed)
            self._idle_watcher.start()

        self._connecting = False
        self._timer = QtCore.QTimer()
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(1000)

    def _ts(self) -> str:
        return datetime.now().strftime("%H:%M:%S.%f")[:-3]

    def fill_tones(self):
        rt_idx = self.comboBox_audio_ringtone.currentIndex()
        ct_idx = self.comboBox_audio_chattone.currentIndex()

        if self.comboBox_audio_ringtone.receivers(QtCore.SIGNAL("currentIndexChanged(int)")) > 0:
            self.comboBox_audio_ringtone.currentIndexChanged.disconnect()
        if self.comboBox_audio_chattone.receivers(QtCore.SIGNAL("currentIndexChanged(int)")) > 0:
            self.comboBox_audio_chattone.currentIndexChanged.disconnect()

        self.comboBox_audio_ringtone.clear()
        self.comboBox_audio_ringtone.addItem("kein Ton", None)
        self.comboBox_audio_ringtone.addItem("Standard", self.tone_manager.get_tone_path(ToneType.RING_TONE))

        self.comboBox_audio_chattone.clear()
        self.comboBox_audio_chattone.addItem("kein Ton", None)
        self.comboBox_audio_chattone.addItem("Standard", self.tone_manager.get_tone_path(ToneType.CHAT_TONE))

        for p in self.tone_manager.get_tones():
            self.comboBox_audio_chattone.addItem(p.stem, p)
            self.comboBox_audio_ringtone.addItem(p.stem, p)

        self.comboBox_audio_ringtone.setCurrentIndex(rt_idx)
        self.comboBox_audio_chattone.setCurrentIndex(ct_idx)

        self.comboBox_audio_ringtone.currentIndexChanged.connect(self._on_audio_ringtone_changed)
        self.comboBox_audio_chattone.currentIndexChanged.connect(self._on_audio_chattone_changed)

    def _connect_headset(self, reconnect: bool = False) -> bool:
        # Anzeige und Tooltip aktualisiert _on_headset_connection
        return self.headset.reconnect() if reconnect else self.headset.connect_device()

    def _retry_headset_connection(self):
        if not self.headset.is_connected() and not self._connect_headset(reconnect=True):
            self.on_log("HEADSET", "Wiederverbindung fehlgeschlagen; warte auf nächste Geräteänderung")

    @staticmethod
    def _audio_device_signature() -> tuple[tuple[str, ...], tuple[str, ...]]:
        ins = tuple(sorted(bytes(d.id()).hex() for d in QMediaDevices.audioInputs()))
        outs = tuple(sorted(bytes(d.id()).hex() for d in QMediaDevices.audioOutputs()))
        return ins, outs

    def _check_audio_devices_changed(self):
        sig = self._audio_device_signature()
        if sig == self._audio_dev_signature:
            return
        self._audio_dev_signature = sig
        self._on_audio_devices_changed()

    def _on_audio_devices_changed(self):
        self.on_log("AUDIO", "Änderung der Audiogeräte erkannt")
        if not self.headset.is_connected() and not self._connect_headset(reconnect=True):
            self._headset_reconnect_timer.start(2000)

        if not self.sip_client.is_active():
            return
        if not self.sip_client.refresh_audio_devices():
            return

        self._fill_audio_devices()
        capture_index = self.comboBox_audio_in.currentData()
        output_index = self.comboBox_audio_out.currentData()
        ring_index = self.comboBox_audio_ring.currentData()
        if capture_index is not None:
            self.sip_client.set_audio_devices(capture_index=capture_index)
        if self.activecallmanager:
            if output_index is not None:
                self.activecallmanager.set_audio_dev_out(output_index)
            if ring_index is not None:
                self.activecallmanager.set_audio_dev_ring(ring_index)

    def on_connected(self):
        self.on_log("START", "CONNECTED!")

    def on_disconnected(self, event):
        self._connecting = False
        self.on_log("ENDE", "Connection LOST!!")

    def on_ready(self):
        self._connecting = False
        self.on_log("START", "Ready!")

        for jid in sorted(self.uci_client.client_roster.keys()):
            item = self.uci_client.client_roster[jid]
            self.on_log("ROSTER", f"{item['name']}: {jid}")
            self.comboBox_kollegenliste.addItem(item["name"], jid)

        async def _get_username():
            username = await self.uci_client.get_username()
            self.on_log("USERNAME", username)
            nachname, vorname = username.split(", ")
            phone_numbers = await self.uci_client.get_available_display_numbers()
            for pn in phone_numbers:
                self.on_log("PHONE", str(pn))
                if pn.id and not pn.groupId:
                    username = f"{vorname}\n{nachname}\n{pn.number}"
                    self.lineEdit_aktuelle_nummer.setText(pn.number)
            self.lineEdit_vorname.setText(vorname)
            self.lineEdit_nachname.setText(nachname)
            self.toolButton_memyselfandi.setText(nachname)
            self.toolButton_memyselfandi.setToolTip(username)

        asyncio.ensure_future(_get_username())

        self._on_stacked_changed(self.stackedWidget.currentIndex())
        if self.checkBox_softphone_verwenden.isChecked():
            asyncio.ensure_future(self._try_register_soft_phone())

    def on_error(self, msg: str):
        self._connecting = False
        self.on_log("ERROR", msg)

    def on_phones_changed(self, phones: list[str]):
        self.on_log("PHONES", f"{','.join(phones)}")
        self.comboBox_primaeres_telefon.blockSignals(True)
        phone = self.comboBox_primaeres_telefon.currentText()
        self.comboBox_primaeres_telefon.clear()
        self.comboBox_primaeres_telefon.addItems(phones)
        if phone:
            self.comboBox_primaeres_telefon.setCurrentText(phone)
        self.comboBox_primaeres_telefon.blockSignals(False)

    def on_primary_phone_changed(self, phone: str):
        self.on_log("PHONES", f"primary phone: {phone}")
        self.comboBox_primaeres_telefon.blockSignals(True)
        self.comboBox_primaeres_telefon.setCurrentText(phone)
        self.comboBox_primaeres_telefon.blockSignals(False)

    def on_function_keys(self, keys: list[FunctionKey]):
        async def _update_function_keys(keys: list[FunctionKey]):
            favoriten_liste: dict[int, FunctionKeyWidget] = {}
            ftasten_liste: dict[int, FunctionKeyWidget] = {}
            max_name_len = max(len(key.name) for key in keys)
            for key in sorted(keys, key=lambda x: x.position):
                self.on_log("FUNCKEYS", self._format_funckey(key, max_name_len))
                if key.state == FunctionKeyState.INVALID:
                    self.on_log("FUNCKEYS", f"discard function key {key.position} ({key.type})")
                    continue
                if key.type not in FunctionKeyWidget.ICONS:
                    self.on_log("FUNCKEYS", f"ignoring function key {key.type}")
                    continue
                if key.type in (FunctionKeyType.BUSY_LAMP_FIELD, FunctionKeyType.QUICK_DIAL):
                    favoriten_liste[key.position] = await self._make_function_key(key)
                else:
                    ftasten_liste[key.position] = await self._make_function_key(key)

            self.scrollArea_favoriten_anrufe.clear()
            for pos in sorted(favoriten_liste):
                self.scrollArea_favoriten_anrufe.add_widget(str(pos), favoriten_liste[pos])

            self.scrollArea_favoriten_funktionstasten.clear()
            for pos in sorted(ftasten_liste):
                self.scrollArea_favoriten_funktionstasten.add_widget(str(pos), ftasten_liste[pos])

        asyncio.ensure_future(_update_function_keys(keys))

    def on_function_key_state(self, key: FunctionKey):
        self.on_log("FUNCKEY", self._format_funckey(key))
        pos = str(key.position)
        if key.type in (FunctionKeyType.BUSY_LAMP_FIELD, FunctionKeyType.QUICK_DIAL):
            w = self.scrollArea_favoriten_anrufe.get_widget(pos)
        else:
            w = self.scrollArea_favoriten_funktionstasten.get_widget(pos)
        if w:
            w.update_status(key)

    def on_call_state(self, call: Call):
        self.activecallmanager.update_call_data(call)

    def _create_redial_menu(self):
        self.redial_menu.clear()
        placeholder = QtGui.QAction("Lade ...", self.redial_menu)
        placeholder.setEnabled(False)
        self.redial_menu.addAction(placeholder)

        async def _fetch_redial_and_fill_menu():
            calllist = await self.uci_client.get_redial_list()
            self.redial_menu.clear()
            for call in calllist:
                if not call.calledNumber:
                    continue
                l = call.calledNumber
                if call.callDescription and call.callDescription != "---":
                    l = f"{call.callDescription}-{l}"
                action = QtGui.QAction(l, self.redial_menu)
                action.triggered.connect(
                    lambda checked=False, number=call.calledNumber: self.activecallmanager.call_number(number)
                )
                self.redial_menu.addAction(action)

        asyncio.ensure_future(_fetch_redial_and_fill_menu())

    def on_new_call_entry(self, call_list_entry: CallListEntry):
        self.on_log("NEW_CALL_LIST_ENTRY", str(call_list_entry))
        self._on_update_call_list()

    def on_user_state(self, state: UserState):
        pixmap = None
        if state.avatarHash:
            p = self.uci_client.get_avatar_path(state.avatarHash)
            if p:
                pixmap = QtGui.QPixmap()
                if not pixmap.load(str(p)):
                    pixmap = None
                    self.on_log("IMAGE", f"Couldn't fetch avatar image: {p}")
        self.toolButton_avatar.set_avatar_pixmap(pixmap)
        self.toolButton_memyselfandi.set_avatar_pixmap(pixmap)
        self.toolButton_memyselfandi.set_telefony_state(state.telephonyState)
        self.toolButton_memyselfandi.set_chat_state(state.chatPresence)
        self.toolButton_memyselfandi.set_do_not_disturb(state.doNotDisturbSetting)
        self.toolButton_memyselfandi.setToolTip(state.chatPresenceMessage)
        self.checkBox_dnd.setChecked(state.doNotDisturbSetting)
        if state.chatPresence == ChatPresence.AVAILABLE:
            self.toolButton_verfuegbar.setChecked(True)
        if state.chatPresence == ChatPresence.DO_NOT_DISTURB:
            self.toolButton_dnd.setChecked(True)
        if state.chatPresence == ChatPresence.AWAY:
            self.toolButton_abwesend.setChecked(True)
        self.lineEdit_abwesenheitsgrund.setText(state.chatPresenceMessage)
        self.lineEdit_abwesenheitsgrund.editingFinished.connect(self._on_chat_availability)
        self.on_log("USERSTATE", f"tel={state.telephonyState.value} chat={state.chatPresence.value} dnd={state.doNotDisturbSetting}   {state.chatPresenceMessage}")

    def on_conference_state(self, ccall: ConferenceCall) -> None:
        self.activecallmanager.update_conference_data(ccall)

    def on_group_settings(self, group_settings: list[GroupSetting]):
        self.comboBox_rufliste_gruppe.blockSignals(True)
        self.comboBox_rufliste_gruppe.clear()
        self.comboBox_rufliste_gruppe.addItem("Alle", "")
        self.listWidget_gruppen.clear()
        for gs in group_settings:
            self.comboBox_rufliste_gruppe.addItem(gs.name)

            gtext = f"{gs.name} (Rufnummern: {",".join([n.number for n in gs.phoneNumbers])})"
            lcbw = LCheckBox(gtext, gs.loggedOn, gs)
            lcbw.lcheckStateChanged.connect(self._on_group_state_changed)
            item = QListWidgetItem()
            item.setSizeHint(lcbw.sizeHint())
            self.listWidget_gruppen.addItem(item)
            self.listWidget_gruppen.setItemWidget(item, lcbw)
        self.comboBox_rufliste_gruppe.blockSignals(False)
        self.on_log("GROUP", self._format_groups(group_settings))

    def on_redirect_settings(self, redirect_settings: list[RedirectSetting]):
        self.on_log("REDIRECT", f"{len(redirect_settings)} redirects available")
        self.listWidget_umleitungen.clear()
        self._redirect_checkboxes.clear()
        for r in redirect_settings:
            enabled = "ON " if r.enabled else "OFF"
            extra = f"  timeout={r.timeout}s" if r.type == RedirectSettingType.TIMEOUT else ""
            g = f"  group={r.groupId}" if r.groupId else ""
            self.on_log("REDIRECT", f"{r.type.value:<8}{r.calledNumber:<20}[{enabled}] -> {r.destinationType.value:<11}: {r.destination:<15}{g}{extra}")

            if r.type == RedirectSettingType.ALWAYS and r.destinationType == RedirectSettingDestinationType.PHONENUMBER and r.destination:
                gtext = f"{r.calledNumber} -> {r.destination}"
                lcbw = LCheckBox(gtext, r.enabled, r)
                if r.groupId:
                    lcbw.setIcon(QtGui.QIcon(u":/SF/groups.svg"))
                lcbw.lcheckStateChanged.connect(self._on_redirect_changed)
                item = QListWidgetItem()
                item.setSizeHint(lcbw.sizeHint())
                self.listWidget_umleitungen.addItem(item)
                self.listWidget_umleitungen.setItemWidget(item, lcbw)

    def on_chat_message(self, jid: str, text: str | None = None):
        self.on_log("CHATMESSAGE", f"<{jid}>: {text}")

        if self.chattoneaktiv and self.chattone:
            self.sip_client.play_tone(self.chattone)

        name = self.uci_client.client_roster[jid]['name']
        if jid not in self._chat_models:
            messages = self.chatdb.get_messages_for_jid(jid)
            self._chat_models[jid] = LMessageModel(name, messages)
            self.chat_add_listwidget(name, jid)
        if text:
            message_id = self.chatdb.add_message(jid, text, False, None, name)
            if message_id:
                stored_message = self.chatdb.get_message(message_id)
                self._chat_models[jid].add_message(stored_message)
                self.toolButton_chat.startBlink(f"Nachricht von {name}")
                w = self.container_favoriten_chat.get_widget(jid)
                w.set_last_timestamp(stored_message.timestamp)

    def on_avatar(self, h: str, path: Path):
        self.on_log("AVATAR", f"{h[:12]}... -> {path.name}")

    def on_soft_phone_registered(self, srinfo: SoftPhoneRegistrationInfo):
        self.on_log("SOFTPHONE_EVENT", f"SoftPhone registered as: {srinfo.sipUserId}")

    async def _try_register_soft_phone(self):
        system = platform.system()
        if system == "Darwin":
            soft_phone_id = "E22FF5B3-38ED-4A5E-966A-80B4785A2FF7"
            label = "MacClient"
        elif system == "Linux":
            soft_phone_id = "D4CC1516-EC90-42C7-8F70-B0853B173232"
            label = "LinuxClient"
        else:
            soft_phone_id = "163C00A2-C2F1-4FFE-9474-49283C379852"
            label = "WinClient"
        self.on_log("SOFTPHONE", f"using softphone ID for {label}")

        in_use = await self.uci_client.is_sip_phone_in_use(soft_phone_id)
        if in_use:
            self.on_log("SOFTPHONE", f"another softphone is currently in use, logging it off.")

        try:
            spconfig = await self.uci_client.register_sip_phone(soft_phone_id)
            self.on_log(
                "SOFTPHONE",
                f"register_sip_phone OK: sipUserId={spconfig.sipUserId}, "
                f"realm={spconfig.sipIP}, port={spconfig.sipPort}",
            )
            self.sip_client.start(spconfig.sipUserId, spconfig.sipPassword, spconfig.sipIP, spconfig.sipPort)
        except Exception as ex:
            if hasattr(ex, "reason"):
                self.on_log("SOFTPHONE", f"register_sip_phone failed: {ex.reason} (status={ex.status})")
            else:
                self.on_log("SOFTPHONE", f"register_sip_phone failed: {ex}")

        self._fill_audio_devices()
        if not self._audio_combo_signals_connected:
            self.comboBox_audio_in.currentIndexChanged.connect(self._on_audio_in_changed)
            self.comboBox_audio_out.currentIndexChanged.connect(self._on_audio_out_changed)
            self.comboBox_audio_ring.currentIndexChanged.connect(self._on_audio_ring_changed)
            self._audio_combo_signals_connected = True
        self._reset_preferences()

    def _fill_audio_devices(self) -> None:
        combos = (self.comboBox_audio_in, self.comboBox_audio_out, self.comboBox_audio_ring)
        selected_names = [combo.currentText() for combo in combos]
        blocked = [combo.blockSignals(True) for combo in combos]
        for combo in combos:
            combo.clear()

        qt_inputs = [device.description() for device in QMediaDevices.audioInputs()]
        qt_outputs = [device.description() for device in QMediaDevices.audioOutputs()]

        audio_devs = self.sip_client.list_audio_devices()
        self.on_log("AUDIO", f"audio_devs: {len(audio_devs)}")
        for device in audio_devs:
            name = device["name"]
            if device["input_count"] > 0:
                in_name = self._match_full_audio_name(name, qt_inputs)
                self.comboBox_audio_in.addItem(in_name, device["index"])
            if device["output_count"] > 0:
                out_name = self._match_full_audio_name(name, qt_outputs)
                self.comboBox_audio_out.addItem(out_name, device["index"])
                self.comboBox_audio_ring.addItem(out_name, device["index"])
            self.on_log("AUDIO", f"DEV {device['index']}: {name} (Input: {device['input_count']}, Output: {device['output_count']})")

        for combo, name in zip(combos, selected_names):
            if name:
                self._set_audio_combo_text(combo, name)
        for combo, was_blocked in zip(combos, blocked):
            combo.blockSignals(was_blocked)

    @staticmethod
    def _match_full_audio_name(name: str, full_names: list[str]) -> str:
        """Ersetzt den von MME auf 31 Zeichen gekürzten pjsua2-Namen durch den vollständigen Qt-Namen."""
        if name in full_names:
            return name
        prefix = name.rstrip()
        if not prefix:
            return name
        matches = {full for full in full_names if full.startswith(prefix)}
        return matches.pop() if len(matches) == 1 else name

    @staticmethod
    def _set_audio_combo_text(combo: QtWidgets.QComboBox, text: str) -> bool:
        if not text:
            combo.setCurrentIndex(0)
            return False
        idx = combo.findText(text)
        if idx < 0:
            prefix = text.rstrip()
            matches = [i for i in range(combo.count()) if prefix and combo.itemText(i).startswith(prefix)]
            idx = matches[0] if len(matches) == 1 else -1
        if idx < 0:
            return False
        combo.setCurrentIndex(idx)
        return True

    def on_log(self, tag: str, msg: str):
        text = f"{self._ts()} {tag}: {msg}"
        print(f"LY {text}", flush=True)
        self.textEdit_log.appendPlainText(text)

    def _start_uci_client(self, login_id: str, password: str, server: str):
        cache_dir = QtCore.QStandardPaths.standardLocations(
            QtCore.QStandardPaths.StandardLocation.CacheLocation
        )
        cache_pfad = Path(cache_dir[0]) / "avatars"
        cache_pfad.mkdir(parents=True, exist_ok=True)
        self.on_log("CACHE", f"Avatar cache directory: {cache_pfad}")

        self.uci_client = UciClient(
            login_id=login_id,
            password=password,
            domain=server,
            resource=self.__class__.__name__,
            avatar_dir=cache_pfad,
        )
        self.uci_client.server_connected.connect(self.on_connected)
        self.uci_client.server_disconnected.connect(self.on_disconnected)
        self.uci_client.ready.connect(self.on_ready)
        self.uci_client.error_occurred.connect(self.on_error)
        self.uci_client.phones_changed.connect(self.on_phones_changed)
        self.uci_client.primary_phone_changed.connect(self.on_primary_phone_changed)
        self.uci_client.function_keys_changed.connect(self.on_function_keys)
        self.uci_client.function_key_state_changed.connect(self.on_function_key_state)
        self.uci_client.call_state_changed.connect(self.on_call_state)
        self.uci_client.new_call_entry.connect(self.on_new_call_entry)
        self.uci_client.user_state_changed.connect(self.on_user_state)
        self.uci_client.conference_state_changed.connect(self.on_conference_state)
        self.uci_client.group_settings_changed.connect(self.on_group_settings)
        self.uci_client.redirect_settings_changed.connect(self.on_redirect_settings)
        self.uci_client.chat_message_received.connect(self.on_chat_message)
        self.uci_client.avatar_ready.connect(self.on_avatar)
        self.uci_client.soft_phone_registered.connect(self.on_soft_phone_registered)
        self.uci_client.connection_reset.connect(self.on_connection_reset)
        self.uci_client.log.connect(self.on_log)
        self.uci_client.start()

        base_url = f"https://{server}/rest"
        self.rest_client = RestClient(base_url, f"{self.__class__.__name__} {VERSION}")
        self.rest_client.login(login_id, password)

        softphones = self.rest_client.get_available_phones()
        for sp in softphones:
            type = sp.starfaceType if sp.starfaceType else "desk telephone"
            self.on_log("PHONE", f"{sp.phoneName}-{sp.phoneType} ({type}) - active: {sp.active}")

        self._kontakt_suche_completer = ContactLineEditCompleter(
            self.lineEdit_anruf, self.rest_client
        )
        self._kontakt_suche_completer.contact_selected.connect(self._on_completion_contact_selected)

        if self.activecallmanager is None:
            self.activecallmanager = CallManager(
                self.comboBox_audio_out.currentData(),
                self.comboBox_audio_ring.currentData(),
                self.comboBox_audio_ringtone.currentData(),
                self.scrollArea_aktive_telefonate,
                self.lineEdit_anruf,
                self.label_anrufer,
                self.label_angerufener,
                self.toolButton_hoehrer_abnehmen,
                self.toolButton_hoehrer_auflegen
            )
            self.activecallmanager.log.connect(self.on_log)
            self.activecallmanager.neuer_anruf.connect(self.toolButton_aktive_telefonate.startBlink)
            self.activecallmanager.mute_changed.connect(self._on_call_mute_changed)

    async def _make_function_key(self, key: FunctionKey) -> FunctionKeyWidget:
        fw = FunctionKeyWidget(key)
        fw.mail_clicked.connect(self._on_mail_clicked)
        fw.chat_clicked.connect(self._on_chat_clicked)
        fw.tel_clicked.connect(self._on_telephone_clicked)
        fw.button_clicked.connect(self._on_quickbutton_clicked)
        return fw

    def on_connection_reset(self):
        self.on_log("SESSION", "(connection.reset)")
        self.uci_client.stop()

    def _on_completion_contact_selected(self, number: str):
        self.on_log("CONTACT_COMPLETER", f"choice: {number}")
        self.activecallmanager.call_number(number)

    def _on_chat_selected(self, jid: str, widget: QWidget):
        if jid not in self._chat_models:
            self._chat_models[jid] = LMessageModel(jid)
        self.listView_chat.setModel(self._chat_models[jid])
        self.lineEdit_chat.setEnabled(True)

    def _on_chat_add(self):
        name = self.comboBox_kollegenliste.currentData(
            role=QtCore.Qt.ItemDataRole.DisplayRole
        )
        jid = self.comboBox_kollegenliste.currentData(
            role=QtCore.Qt.ItemDataRole.UserRole
        )
        self.chat_add_listwidget(name, jid)

    def chat_add_listwidget(self, name: str, jid: str):
        self.on_log("CHATADD", f"{name}, {jid}")

        chatwidget = ChatWidget(name, jid)
        self.container_favoriten_chat.add_widget(jid, chatwidget, select=True)

    def _start_call(self):
        if self._kontakt_suche_completer.consume_completer_activation():
            return
        number = self.lineEdit_anruf.text()
        self.on_log("DIRECTCALL", f"anruf_starten: {number}")
        if number:
            self.activecallmanager.call_number(number)

    def _send_chat_message(self):
        text = self.lineEdit_chat.text()
        self.lineEdit_chat.setText("")

        jid = self.container_favoriten_chat.get_selected_id()
        if jid:
            receivername = self.uci_client.client_roster[jid]["name"]
            self.uci_client.send_chat(jid, text)
            message_id = self.chatdb.add_message(jid, text, True, None, receivername)
            if message_id:
                stored_message = self.chatdb.get_message(message_id)
                self._chat_models[jid].add_message(stored_message)
                w = self.container_favoriten_chat.get_widget(jid)
                w.set_last_timestamp(stored_message.timestamp)

    def _on_audio_ringtone_clicked(self):
        if self.sip_client.is_playing:
            self.sip_client.stop_tone()
            self.toolButton_audio_ringtone.setIcon(QtGui.QIcon(":/SF/play_circle.svg"))
            idx = self.comboBox_audio_ring.currentData()
            self.sip_client.set_audio_devices(playback_index=idx)
        else:
            p = self.comboBox_audio_ringtone.currentData()
            if p and p.exists():
                self.toolButton_audio_ringtone.setIcon(QtGui.QIcon(":/SF/stop_circle.svg"))
                idx = self.comboBox_audio_ring.currentData()
                self.sip_client.set_audio_devices(playback_index=idx)
                b = self.sip_client.play_tone(p, loop=True)
                if not b:
                    self.toolButton_audio_ringtone.setIcon(QtGui.QIcon(":/SF/play_circle.svg"))
                    idx = self.comboBox_audio_ring.currentData()
                    self.sip_client.set_audio_devices(playback_index=idx)

    def _on_audio_chattone_clicked(self):
        if self.chattone:
            self.sip_client.play_tone(self.chattone, loop=False)

    def _on_audio_ring_clicked(self):
        if self.sip_client.is_playing:
            self.sip_client.stop_tone()
            self.toolButton_audio_ring.setIcon(QtGui.QIcon(":/SF/play_circle.svg"))
            idx = self.comboBox_audio_ring.currentData()
            self.sip_client.set_audio_devices(playback_index=idx)
        else:
            self.toolButton_audio_ring.setIcon(QtGui.QIcon(":/SF/stop_circle.svg"))
            idx = self.comboBox_audio_ring.currentData()
            self.sip_client.set_audio_devices(playback_index=idx)
            self.sip_client.play_tone_name(ToneType.TESTTONE, loop=True)

    def _on_audio_out_clicked(self):
        if self.sip_client.is_playing:
            self.sip_client.stop_tone()
            self.toolButton_audio_out.setIcon(QtGui.QIcon(":/SF/play_circle.svg"))
            idx = self.comboBox_audio_ring.currentData()
            self.sip_client.set_audio_devices(playback_index=idx)
        else:
            self.toolButton_audio_out.setIcon(QtGui.QIcon(":/SF/stop_circle.svg"))
            idx = self.comboBox_audio_out.currentData()
            self.sip_client.set_audio_devices(playback_index=idx)
            self.sip_client.play_tone_name(ToneType.TESTTONE, loop=True)

    def _on_audio_in_changed(self):
        name = self.comboBox_audio_in.currentText()
        idx = self.comboBox_audio_in.currentData()
        self.on_log("AUDIO", f"ändere Eingang zu {name} ({idx})")
        self.sip_client.set_audio_devices(capture_index=idx)

    def _on_audio_out_changed(self):
        name = self.comboBox_audio_out.currentText()
        idx = self.comboBox_audio_out.currentData()
        if self.activecallmanager:
            self.activecallmanager.set_audio_dev_out(idx)
        self.on_log("AUDIO", f"ändere Ausgang zu {name} ({idx})")

    def _on_audio_ring_changed(self):
        name = self.comboBox_audio_ring.currentText()
        idx = self.comboBox_audio_ring.currentData()
        if self.activecallmanager:
            self.activecallmanager.set_audio_dev_ring(idx)
        self.on_log("AUDIO", f"ändere Klingel zu {name} ({idx})")

    def _on_audio_ringtone_changed(self):
        idx = self.comboBox_audio_ringtone.currentData()
        if self.activecallmanager:
            self.activecallmanager.set_ring_tone_path(idx)

    def _on_audio_chattone_changed(self):
        self.chattone = self.comboBox_audio_chattone.currentData()

    def _on_add_ringtone_clicked(self):
        dateipfade, _ = QFileDialog.getOpenFileNames(
            self,
            "Klingeltöne auswählen",
            "",
            "WAV-Dateien (*.wav);;Alle Dateien (*)",
        )
        if dateipfade:
            self.tone_manager.copy_tones(dateipfade)
            self.fill_tones()
            self.on_log("AUDIO", f"{len(dateipfade)} ringtones imported")

    def _on_dnd_clicked(self, state: QtCore.Qt.CheckState):
        active = state == QtCore.Qt.CheckState.Checked
        self.on_log("DND", f"switching DND to {'ON' if active else 'OFF'}")

        if self.uci_client is None:
            return

        asyncio.ensure_future(
            self.uci_client.set_do_not_disturb_setting(active)
        )

    def _on_chat_available(self, triggered: QtGui.QAction):
        self._on_chat_availability()

    def _on_chat_away(self, triggered: QtGui.QAction):
        self._on_chat_availability("away")

    def _on_chat_dnd(self, triggered: QtGui.QAction):
        self._on_chat_availability("dnd")

    def _on_avatar_clicked(self):
        self.on_log("AVATAR", "CLICKED")
        dateipfad, _ = QFileDialog.getOpenFileName(
            self,
            "Avatarbild auswählen",
            "",
            "Bilder (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;Alle Dateien (*)",
        )

        if dateipfad:
            self.on_log("AVATAR", f"Datei ausgewählt: {dateipfad}")
            asyncio.ensure_future(
                self.uci_client.set_avatar_image(dateipfad)
            )
        else:
            self.on_log("AVATAR", "Auswahl abgebrochen")

    def _on_avatar_clear(self):
        self.on_log("AVATAR", "CLEAR IMAGE")

        asyncio.ensure_future(
            self.uci_client.clear_avatar_image()
        )

    def _on_chat_availability(self, text: str | None = None):
        self.on_log("CHAT_AVAILABILITY", f"chat availability: {text}")
        if self.uci_client is None:
            return

        reason = self.lineEdit_abwesenheitsgrund.text()
        if reason:
            self.on_log("CHAT_AVAILABILITY", f" reason: {reason}")
        self.uci_client.set_chat_presence(text, reason)

    def _on_mail_clicked(self, address: str):
        if not address:
            return
        self.on_log("MAIL", f"mailto {address}")
        QtGui.QDesktopServices.openUrl(QtCore.QUrl(f"mailto:{address}", QtCore.QUrl.ParsingMode.TolerantMode))

    def _on_url_clicked(self, url: str):
        if not url:
            return
        self.on_log("URL", f"open url {url}")
        QtGui.QDesktopServices.openUrl(QtCore.QUrl(url, QtCore.QUrl.ParsingMode.TolerantMode))

    def _on_chat_clicked(self, adresse: str):
        if not adresse:
            return
        self.on_log("CHAT", f"starting chat with {adresse}")
        self.buttonGroup_hauptmenu.button(3).setChecked(True)
        self.stackedWidget.setCurrentIndex(3)
        self.on_chat_message(adresse)
        self.lineEdit_chat.setFocus()

    def _on_telephone_clicked(self, number: str):
        if not number:
            return
        self.activecallmanager.call_number(number)

    def _on_com_clicked(self, userdata: dict):
        if "telephone" in userdata:
            self._on_telephone_clicked(userdata["telephone"])
        elif "e-mail" in userdata:
            self._on_mail_clicked(userdata["e-mail"])
        elif "url" in userdata:
            self._on_url_clicked(userdata["url"])

    def _on_quickbutton_clicked(self, function_key_id: str):
        if not function_key_id:
            return
        self.on_log("CALL", f"short dial clicked: {function_key_id}")

        asyncio.ensure_future(
            self.uci_client.press_function_key(function_key_id)
        )

    def _on_call_list_clicked(self, selected: QtCore.QItemSelection, deselected: QtCore.QItemSelection):
        index = selected.indexes()[0]
        if not index.isValid():
            return

        anruf_selected: CallListEntry = self.calltablemodel.data(index, QtCore.Qt.ItemDataRole.UserRole)
        self.toolButton_add_to_contacts.setEnabled(False)
        self.toolButton_rueckruf.setEnabled(True)
        if anruf_selected.callDescription == "---" and anruf_selected.callPartnerAccountId == "0":
            if anruf_selected.direction == CallListEntryDirection.OUTBOUND:
                if anruf_selected.calledNumber:
                    self.toolButton_add_to_contacts.setEnabled(True)
            else:
                if anruf_selected.callerNumber:
                    self.toolButton_add_to_contacts.setEnabled(True)

    def _get_number_form_selected_calllist(self) -> str | None:
        indexes = self.tableView_anrufe.selectionModel().selectedIndexes()
        if not indexes:
            return
        index = indexes[0]
        selected_call: CallListEntry = self.calltablemodel.data(index, QtCore.Qt.ItemDataRole.UserRole)
        new_number = None
        if selected_call.direction == CallListEntryDirection.OUTBOUND:
            if selected_call.calledNumber:
                new_number = selected_call.calledNumber
        else:
            if selected_call.callerNumber:
                new_number = selected_call.callerNumber
        return new_number

    def _on_add_to_contacts(self):
        if number := self._get_number_form_selected_calllist():
            self.stackedWidget.setCurrentIndex(4)
            self._on_contact_add()
            self.lineEdit_kontakt_rufnummer.setText(number)

    def _on_rueckruf_clicked(self):
        if number := self._get_number_form_selected_calllist():
            self.activecallmanager.call_number(number)

    def _on_contact_clicked(self, selected: QtCore.QItemSelection, deselected: QtCore.QItemSelection):
        index = selected.indexes()[0]
        if not index.isValid():
            return

        selected_contact = self.addressbooktablemodel.data(index, QtCore.Qt.ItemDataRole.UserRole)
        self._selected_contact = self.rest_client.get_contact(selected_contact)
        for b in self._selected_contact.blocks:
            match b.name:
                case "contact":
                    for a in b.attributes:
                        if a.displayKey == DisplayKey.NAME:
                            self.lineEdit_kontakt_vorname.setText(a.value)
                        if a.displayKey == DisplayKey.SURNAME:
                            self.lineEdit_kontakt_nachname.setText(a.value)
                        if a.displayKey == DisplayKey.COMPANY:
                            self.lineEdit_kontakt_firma.setText(a.value)
                case "address":
                    for a in b.attributes:
                        if a.displayKey == DisplayKey.USER_DEFINED:
                            if a.name == "street":
                                self.lineEdit_kontakt_strasse.setText(a.value)
                            if a.name == "city":
                                self.lineEdit_kontakt_stadt.setText(a.value)
                            if a.name == "state":
                                self.lineEdit_kontakt_bundesland.setText(a.value)
                        if a.displayKey == DisplayKey.POSTAL_CODE:
                            self.lineEdit_kontakt_plz.setText(a.value)
                case "telephone":
                    for a in b.attributes:
                        if a.displayKey == DisplayKey.PHONE_NUMBER:
                            self.lineEdit_kontakt_rufnummer.setText(a.value)
                            self.toolButton_kontakt_rufnummer.setUserData({"telephone": a.value})
                        if a.displayKey == DisplayKey.PRIVATE_PHONE_NUMBER:
                            self.lineEdit_kontakt_nummer_privat.setText(a.value)
                            self.toolButton_kontakt_nummer_privat.setUserData({"telephone": a.value})
                        if a.displayKey == DisplayKey.MOBILE_PHONE_NUMBER:
                            self.lineEdit_kontakt_nummer_mobil.setText(a.value)
                            self.toolButton_kontakt_nummer_mobil.setUserData({"telephone": a.value})
                        if a.displayKey == DisplayKey.FAX_NUMBER:
                            self.lineEdit_kontakt_nummer_fax.setText(a.value)
                case "email":
                    for a in b.attributes:
                        if a.displayKey == DisplayKey.EMAIL:
                            self.lineEdit_kontakt_email.setText(a.value)
                            self.toolButton_kontakt_email.setUserData({"e-mail": a.value})
                        if a.displayKey == DisplayKey.URL:
                            self.lineEdit_kontakt_url.setText(a.value)
                            self.toolButton_kontakt_url.setUserData({"url": a.value})
                case "comment":
                    for a in b.attributes:
                        if a.displayKey == DisplayKey.USER_DEFINED:
                            if a.name == "comment":
                                self.lineEdit_kontakt_kommentar.setText(a.value)
        for w in (self.lineEdit_kontakt_vorname, self.lineEdit_kontakt_nachname,
                  self.lineEdit_kontakt_firma, self.lineEdit_kontakt_strasse,
                  self.lineEdit_kontakt_plz, self.lineEdit_kontakt_stadt,
                  self.lineEdit_kontakt_bundesland, self.lineEdit_kontakt_rufnummer,
                  self.lineEdit_kontakt_nummer_privat, self.lineEdit_kontakt_nummer_mobil,
                  self.lineEdit_kontakt_nummer_fax, self.lineEdit_kontakt_email,
                  self.lineEdit_kontakt_url, self.lineEdit_kontakt_kommentar):
            w.setEnabled(self._selected_contact.editable)
        self.toolButton_kontakt_del.setEnabled(self._selected_contact.editable)
        self.buttonBox_kontakt.setEnabled(self._selected_contact.editable)

    def _on_contact_add(self):
        self.on_log("CONTACT", "ADD")
        self._selected_contact = None
        for w in (self.lineEdit_kontakt_vorname, self.lineEdit_kontakt_nachname,
                  self.lineEdit_kontakt_firma, self.lineEdit_kontakt_strasse,
                  self.lineEdit_kontakt_plz, self.lineEdit_kontakt_stadt,
                  self.lineEdit_kontakt_bundesland, self.lineEdit_kontakt_rufnummer,
                  self.lineEdit_kontakt_nummer_privat, self.lineEdit_kontakt_nummer_mobil,
                  self.lineEdit_kontakt_nummer_fax, self.lineEdit_kontakt_email,
                  self.lineEdit_kontakt_url, self.lineEdit_kontakt_kommentar):
            w.setEnabled(True)
            w.setText("")
        self.toolButton_kontakt_del.setEnabled(True)
        self.buttonBox_kontakt.setEnabled(True)
        self.lineEdit_kontakt_vorname.setFocus()

    def _on_contact_del(self):
        if not self._selected_contact:
            return

        self.on_log("CONTACT", f"DELETE {self._selected_contact.id}")
        self.rest_client.del_contact(self._selected_contact.id)
        self._on_contact_add()
        self._on_update_address_list()

    def _on_contact_new(self):
        if self.pushButton_kontakte_privat.isChecked():
            ab = AddressBook.PRIVATE
        else:
            ab = AddressBook.PUBLIC
        c_id = str(uuid.uuid4())
        tag_dict = self.rest_client.get_tag_by_addressbook_type(ab)
        tag = Tag(id=tag_dict["id"], name=tag_dict["name"])
        self.on_log("CONTACT", f"NEW {c_id}")

        contact_block = Block(
            name="contact",
            resourceKey="de.vertico.starface.addressbook.block.label_contact",
            attributes=[
                Attribute(
                    displayKey=DisplayKey.NAME,
                    name="firstname",
                    value=self.lineEdit_kontakt_vorname.text(),
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_firstname",
                ),
                Attribute(
                    displayKey=DisplayKey.SURNAME,
                    name="familyname",
                    value=self.lineEdit_kontakt_nachname.text(),
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_lastname",
                ),
                Attribute(
                    displayKey=DisplayKey.COMPANY,
                    name="company",
                    value=self.lineEdit_kontakt_firma.text(),
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_company",
                ),
            ],
        )

        address_block = Block(
            name = "address",
            resourceKey="de.vertico.starface.addressbook.block.label_address",
            attributes=[
              Attribute(
                  displayKey=DisplayKey.USER_DEFINED,
                  i18nDisplayName="de.vertico.starface.addressbook.line.label_street",
                  name="street",
                  value=self.lineEdit_kontakt_strasse.text(),
              ),
                Attribute(
                    displayKey=DisplayKey.POSTAL_CODE,
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_zipcode",
                    name="postcode",
                    value=self.lineEdit_kontakt_plz.text()
                ),
                Attribute(
                    displayKey=DisplayKey.USER_DEFINED,
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_city",
                    name="city",
                    value=self.lineEdit_kontakt_stadt.text(),
                ),
                Attribute(
                    displayKey=DisplayKey.USER_DEFINED,
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_state",
                    name="state",
                    value=self.lineEdit_kontakt_bundesland.text(),
                ),
            ],
        )

        telephone_block = Block(
            name="telephone",
            resourceKey="de.vertico.starface.addressbook.block.label_telephone",
            attributes=[
                Attribute(
                    displayKey=DisplayKey.PHONE_NUMBER,
                    name="phone",
                    value=self.lineEdit_kontakt_rufnummer.text(),
                    additionalValues={"SHORTDIAL": ""},
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_telephonenumber",
                ),
                Attribute(
                    displayKey=DisplayKey.MOBILE_PHONE_NUMBER,
                    name="mobile",
                    value=self.lineEdit_kontakt_nummer_mobil.text(),
                    additionalValues={"SHORTDIAL": ""},
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_mobiletelephonenumber",
                ),
                Attribute(
                    displayKey=DisplayKey.PRIVATE_PHONE_NUMBER,
                    name="mobile",
                    value=self.lineEdit_kontakt_nummer_privat.text(),
                    additionalValues={"SHORTDIAL": ""},
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_privatetelephonenumber",
                ),
                Attribute(
                    displayKey=DisplayKey.FAX_NUMBER,
                    name="fax",
                    value=self.lineEdit_kontakt_nummer_fax.text(),
                    additionalValues={"SHORTDIAL": ""},
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_faxtelephonenumber",
                ),
            ],
        )

        email_block = Block(
            name="email",
            resourceKey="de.vertico.starface.addressbook.block.label_email",
            attributes=[
                Attribute(
                    displayKey=DisplayKey.EMAIL,
                    name="e-mail",
                    value=self.lineEdit_kontakt_email.text(),
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_email",
                ),
                Attribute(
                    displayKey=DisplayKey.URL,
                    name="url",
                    value=self.lineEdit_kontakt_url.text(),
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_www",
                ),
            ],
        )

        comment_block = Block(
            name="comment",
            resourceKey="de.vertico.starface.addressbook.block.label_comment",
            attributes=[
                Attribute(
                    displayKey=DisplayKey.USER_DEFINED,
                    name="comment",
                    value=self.lineEdit_kontakt_kommentar.text(),
                    i18nDisplayName="de.vertico.starface.addressbook.line.label_comment",
                ),
            ],
        )

        new_contact = Contact(
            id=c_id,
            editable=True,
            accountId=0,
            tags=[tag],
            blocks=[contact_block, address_block, telephone_block, email_block, comment_block],
        )

        created_contact = self.rest_client.new_contact(new_contact)
        self._on_contact_add()
        self._on_update_address_list()
        self.on_log("CONTACT", f"contact added with ID: {created_contact.id}")

    def _on_contact_update(self):
        self.on_log("CONTACT", f"UPDATE {self._selected_contact.id}")

        for b in self._selected_contact.blocks:
            match b.name:
                case "comment":
                    for a in b.attributes:
                        if a.displayKey == DisplayKey.USER_DEFINED and a.name == "comment":
                            a.value = self.lineEdit_kontakt_kommentar.text()
                case "email":
                    for a in b.attributes:
                        if a.displayKey == DisplayKey.EMAIL:
                            a.value = self.lineEdit_kontakt_email.text()
                        if a.displayKey == DisplayKey.URL:
                            a.value = self.lineEdit_kontakt_url.text()
                case "telephone":
                    for a in b.attributes:
                        if a.displayKey == DisplayKey.PHONE_NUMBER:
                            a.value = self.lineEdit_kontakt_rufnummer.text()
                        if a.displayKey == DisplayKey.MOBILE_PHONE_NUMBER:
                            a.value = self.lineEdit_kontakt_nummer_mobil.text()
                        if a.displayKey == DisplayKey.PRIVATE_PHONE_NUMBER:
                            a.value = self.lineEdit_kontakt_nummer_privat.text()
                        if a.displayKey == DisplayKey.FAX_NUMBER:
                            a.value = self.lineEdit_kontakt_nummer_fax.text()
                case "address":
                    for a in b.attributes:
                        if a.displayKey == DisplayKey.USER_DEFINED and a.name == "street":
                            a.value = self.lineEdit_kontakt_strasse.text()
                        if a.displayKey == DisplayKey.POSTAL_CODE:
                            a.value = self.lineEdit_kontakt_plz.text()
                        if a.displayKey == DisplayKey.USER_DEFINED and a.name == "city":
                            a.value = self.lineEdit_kontakt_stadt.text()
                        if a.displayKey == DisplayKey.USER_DEFINED and a.name == "state":
                            a.value = self.lineEdit_kontakt_bundesland.text()
                case "contact":
                    for a in b.attributes:
                        if a.displayKey == DisplayKey.NAME:
                            a.value = self.lineEdit_kontakt_vorname.text()
                        if a.displayKey == DisplayKey.SURNAME:
                            a.value = self.lineEdit_kontakt_nachname.text()
                        if a.displayKey == DisplayKey.COMPANY:
                            a.value = self.lineEdit_kontakt_firma.text()

        self.rest_client.update_contact(self._selected_contact)

    def _on_contact_save(self):
        if not self._selected_contact:
            self._on_contact_new()
        else:
            self._on_contact_update()

    def _on_primary_phone(self, phone_id: str):
        self.on_log("PRIMARY_PHONE", f"primary {phone_id}")

        if self.uci_client is None:
            return

        asyncio.ensure_future(
            self.uci_client.set_primary_phone(phone_id)
        )

    def _on_log_trenner(self):
        self.textEdit_log.appendPlainText("─"*80)

    def _on_log_clear(self):
        self.textEdit_log.clear()

    def _on_group_state_changed(self, state: bool, group_settings: GroupSetting):
        self.on_log("GROUP_STATE_CHANGED", f"{group_settings.id}: {state}")
        asyncio.ensure_future(
            self.uci_client.set_group_settings(group_settings.id, state)
        )

    def _on_redirect_changed(self, checked: bool, redirect_settings: RedirectSetting):
        redirect_settings.enabled = checked
        asyncio.ensure_future(
            self.uci_client.set_redirect_setting(redirect_settings)
        )

    def _on_stacked_changed(self, index: int):
        if index in self._stack_shown:
            return
        self._stack_shown.append(index)

        if index == 2:
            self._on_update_call_list()
        elif index == 3:
            self._on_update_chat_list()
        elif index == 4:
            self._on_update_address_list()

    def _on_update_call_list(self):
        self.on_log("CALLLIST", "UPDATE REQUEST")
        self.toolButton_add_to_contacts.setEnabled(False)
        self.toolButton_rueckruf.setEnabled(False)
        self.calltablemodel.clearData()
        self._load_call_list()

    def _on_extend_call_list(self, offset: int):
        self.on_log("CALLLIST", "EXTEND REQUEST")
        self._load_call_list(offset)

    def _load_call_list(self, offset: int = 0):
        order_direction = self.comboBox_rufliste_sortieren.currentData()
        kind = list(CallPresets)[self.comboBox_rufliste_anrufe.currentIndex()]
        period = list(Period)[self.comboBox_rufliste_zeitraum.currentIndex()]
        group = self.comboBox_rufliste_gruppe.currentData()

        async def _fetch_and_process():
            call_list = await self.uci_client.get_call_list(
                kind=kind,
                period=period,
                group_id=group,
                order_direction=order_direction,
                offset=offset,
            )
            self.calltablemodel.addData(call_list)
            self.on_log("CALLLIST",f"count: {call_list.totalCount}, period {call_list.startAfter} -> {call_list.startBefore}")

        asyncio.ensure_future(_fetch_and_process())

    def _on_update_address_list(self):
        self.on_log("ADDRESSLIST", "UPDATE REQUEST")
        self.addressbooktablemodel.clear_data()
        self._load_address_list()

    def _on_extend_address_list(self, page: int):
        self.on_log("ADDRESSLIST", f"EXTEND REQUEST TO PAGE {page}")
        self._load_address_list(page)

    def _load_address_list(self, page: int = 0):
        search = self.lineEdit_kontakte_suche.text()
        tag = None
        bt = self.buttonGroup_kontakte.checkedButton()
        if bt == self.pushButton_kontakte_oeffentlich:
            tag = AddressBook.PUBLIC
        elif bt == self.pushButton_kontakte_benutzer:
            tag = AddressBook.LOCAL
        elif bt == self.pushButton_kontakte_privat:
            tag = AddressBook.PRIVATE
        data = self.rest_client.get_contacts(tag=tag, search_terms=search if search else None, page=page)
        self.addressbooktablemodel.add_data(data)

    def _on_animation_check_state_changed(self):
        self.stackedWidget.setActive(self.checkBox_animation.isChecked())

    def _on_import_chat_clicked(self):
        self.on_log("CHAT", "IMPORTING CHAT HISTORY")
        jabber_jid = self.uci_client.get_jabber_id()
        if not jabber_jid:
            jabber_jid = f"{self.login_id}@{self.server}"
        msg = self.chatdb.import_chat_history(jabber_jid=jabber_jid, password=self.lineEdit_chat_secretkey.text())
        self._on_update_chat_list()
        self.on_log("CHATHISTORY", msg)
        QMessageBox.information(self, "Chat-Historie", msg)

    def _on_update_chat_list(self):
        for jid in self.chatdb.list_contacts():
            if jid not in self._chat_models:
                name = self.uci_client.client_roster[jid]['name']
                messages = self.chatdb.get_messages_for_jid(jid)
                self._chat_models[jid] = LMessageModel(name, messages)
                self.chat_add_listwidget(name, jid)
                w = self.container_favoriten_chat.get_widget(jid)
                w.set_last_timestamp(messages[-1].timestamp)

    def _on_headset_hook_off(self):
        self.on_log("HEADSET", "HookOff Event empfangen")
        # Fall A: Eingehender Anruf -> Annehmen
        if self.activecallmanager.has_incoming_call():
            self.activecallmanager.answer_incoming_call()
        elif self.lineEdit_anruf.text().strip():
            self._start_call()
        else:
            self.lineEdit_anruf.setFocus()

    def _on_headset_hook_on(self):
        self.on_log("HEADSET", "HookOn Event empfangen")
        # Fall B: Aktives Gespräch oder eingehender Anruf -> Auflegen/Abweisen
        if self.sip_client.active_call or self.activecallmanager.has_incoming_call():
            self.activecallmanager.hangup_active_call()

    def _on_headset_reject_call(self):
        self.on_log("HEADSET", "Reject Call Event empfangen")
        if not self.activecallmanager.reject_incoming_call():
            # Headset hat lokal abgewiesen, die App kennt keinen klingelnden Anruf mehr
            self.headset.set_ringing(False)

    def _on_headset_volume_up(self):
        self.on_log("HEADSET", "Lauter Event empfangen")

    def _on_headset_volume_down(self):
        self.on_log("HEADSET", "Leiser Event empfangen")

    def _on_headset_battery(self, level: int, charging: bool, low: bool):
        self.label_battery_headset.setVisible(True)
        self.label_battery_percent.setVisible(True)
        self.label_battery_percent.setText(f"{level} %")
        self.label_battery_charging.setVisible(charging)
        self.label_battery_alert.setVisible(low)
        extra = []
        if charging:
            extra.append("lädt")
        if low:
            extra.append("schwach")
        self.on_log("HEADSET", f"Akku {level} %" + (f" ({', '.join(extra)})" if extra else ""))

    def _on_headset_connection(self, connected: bool, name: str):
        self.on_log("HEADSET", f"{name} verbunden" if connected else "Headset getrennt")
        self.label_battery_headset.setToolTip(name or "Kein unterstütztes Headset verbunden")
        self.label_battery_headset.setVisible(connected)
        # Akkustand ist nach dem (Wieder-)Verbinden unbekannt, bis battery_changed kommt
        self.label_battery_percent.setVisible(False)
        self.label_battery_charging.setVisible(False)
        self.label_battery_alert.setVisible(False)
        if connected:
            self._headset_reconnect_timer.stop()

    def _on_headset_cradle(self, undocked: bool):
        # Annehmen/Auflegen beim Entnehmen/Zurücklegen übernimmt der HeadsetManager
        # (über hook_off_pressed / hook_on_pressed), hier nur Information.
        self.on_log("HEADSET", f"cradle {'off' if undocked else 'on'}")

    def _on_headset_toggle_mic(self):
        self.on_log("HEADSET", "toggle mic")
        self.activecallmanager.toggle_mute_active_call()

    def _on_headset_set_ringing(self, ringing: bool):
        self.on_log("HEADSET", f"set ringing {ringing}")
        self.headset.set_ringing(ringing)

    def _on_call_mute_changed(self, muted: bool):
        self.on_log("HEADSET", f"Mute-Zustand geändert -> {muted}")
        self.headset.set_muted(muted)

    def _on_headset_call_state(self, call: SipCall, call_state: str):
        self.on_log("HEADSET", f"new call state: {call_state}")
        # Klingeln beenden, sobald der Anruf angenommen oder beendet wurde
        if call_state in ("CONFIRMED", "CONNECTED"):
            self.on_log("HEADSET", "STOP RING, OFF HOOK")
            self.headset.set_ringing(False)
            self.headset.set_off_hook(True)
        elif call_state in ("DISCONNECTED", "IDLE"):
            self.on_log("HEADSET", "STOP RING, ON HOOK")
            self.headset.set_ringing(False)
            self.headset.set_off_hook(False)
            self.headset.set_muted(False)

    def _on_user_idle_changed(self, is_idle: bool):
        if not self.uci_client or not self.uci_client.is_connected():
            return

        if is_idle:
            self.on_log("IDLE", "Benutzer ist inaktiv -> Setze Status auf 'Abwesend'")
            self.uci_client.set_chat_presence("away", self.settings.autoaway_message)
            self.toolButton_abwesend.setChecked(True)
        else:
            self.on_log("IDLE", "Benutzer ist wieder aktiv -> Setze Status auf 'Verfügbar'")
            self.uci_client.set_chat_presence(None, "")
            self.toolButton_verfuegbar.setChecked(True)

    def _on_tick(self):
        if self.uci_client and self.uci_client.is_connected():
            return

        if self._connecting:
            return

        if self.login_id and self.server:
            if not self.password:
                dlg = LoginDialog(self, self.login_id or "")
                if dlg.exec() != QDialog.DialogCode.Accepted:
                    return

                self.login_id, self.password = dlg.get_credentials()
                if not self.login_id or not self.password:
                    return

                self.settings.login_id = self.login_id
                self.lineEdit_loginid.setText(self.login_id)
                self.settings.password = self.password if self.settings.save_password else None

            if self.password:
                self._connecting = True
                if self.uci_client is not None:
                    try:
                        self.uci_client.stop()
                    except:
                        pass
                    self.uci_client = None
                self._start_uci_client(self.login_id, self.password, self.server)

    def _save_preferences(self):
        cfg = self.settings
        cfg.login_id = self.lineEdit_loginid.text()
        cfg.server = self.lineEdit_server.text()
        cfg.save_password = self.checkBox_passwort_speichern.isChecked()
        cfg.use_softphone = self.checkBox_softphone_verwenden.isChecked()
        cfg.ringtone = self.comboBox_audio_ringtone.currentText()
        cfg.chattone_active = self.checkBox_sound_on_chatmessage.isChecked()
        cfg.chattone = self.comboBox_audio_chattone.currentText()
        cfg.audio_in = self.comboBox_audio_in.currentText()
        cfg.audio_out = self.comboBox_audio_out.currentText()
        cfg.audio_ring = self.comboBox_audio_ring.currentText()
        cfg.animation = self.checkBox_animation.isChecked()
        cfg.autoaway = self.lineEdit_autoaway_timeout.text()
        if hasattr(self, "_idle_watcher"):
            self._idle_watcher.set_idle_threshold(60*cfg.autoaway)
        cfg.autoaway_message = self.lineEdit_autoaway_message.text()

        if not cfg.save_password:
            cfg.password = None
        cfg.sync()

        self._apply_credentials()
        self._apply_softphone_state()

    def _apply_credentials(self):
        cfg = self.settings
        if self.login_id == cfg.login_id and self.server == cfg.server:
            return

        self.login_id = cfg.login_id
        self.server = cfg.server
        self.password = cfg.password

        if self.uci_client is not None:
            try:
                self.uci_client.stop()
            except:
                pass
            self.uci_client = None

        self._connecting = False

    def _apply_softphone_state(self):
        if not self.sip_client:
            return

        use_softphone = self.checkBox_softphone_verwenden.isChecked()
        if self.sip_client.is_active() and not use_softphone:
            self.sip_client.stop()
            self.on_log("SIP", "STOPPED")
        if self.uci_client and self.uci_client.is_connected() and not self.sip_client.is_active() and use_softphone:
            self.on_log("SIP", "STARTING")
            asyncio.ensure_future(self._try_register_soft_phone())

    def _reset_preferences(self):
        if not keyring_available():
            self.checkBox_passwort_speichern.setEnabled(False)
            self.checkBox_passwort_speichern.setToolTip("Kein Schlüsselspeicher des Systems verfügbar (GNOME Keyring / KWallet).")
        cfg = self.settings
        self.lineEdit_loginid.setText(cfg.login_id)
        self.lineEdit_server.setText(cfg.server)
        self.checkBox_passwort_speichern.setChecked(cfg.save_password)
        self.checkBox_softphone_verwenden.setChecked(cfg.use_softphone)
        self.checkBox_animation.setChecked(cfg.animation)
        self.lineEdit_autoaway_timeout.setText(str(cfg.autoaway))
        self.lineEdit_autoaway_message.setText(cfg.autoaway_message)

        self._set_combo_text(self.comboBox_audio_ringtone, cfg.ringtone)

        self.chattoneaktiv = cfg.chattone_active
        self.checkBox_sound_on_chatmessage.setChecked(self.chattoneaktiv)

        if self._set_combo_text(self.comboBox_audio_chattone, cfg.chattone):
            self.chattone = self.comboBox_audio_chattone.currentData()

        self._set_audio_combo_text(self.comboBox_audio_in, cfg.audio_in)
        self._set_audio_combo_text(self.comboBox_audio_out, cfg.audio_out)
        self._set_audio_combo_text(self.comboBox_audio_ring, cfg.audio_ring)

    @staticmethod
    def _set_combo_text(combo: QtWidgets.QComboBox, text: str) -> bool:
        if text:
            combo.setCurrentText(text)
            return True
        combo.setCurrentIndex(0)
        return False

    def closeEvent(self, ev: QtGui.QCloseEvent) -> None:

        if hasattr(self, "_timer"):
            self._timer.stop()

        if hasattr(self, "_audio_devices_timer"):
            self._audio_devices_timer.stop()

        if hasattr(self, "_headset_reconnect_timer"):
            self._headset_reconnect_timer.stop()

        if hasattr(self, "_idle_watcher"):
            self._idle_watcher.stop()

        if self.uci_client and self.uci_client.is_connected():
            self.uci_client.disconnect()

        if self.rest_client:
            self.rest_client.logout()

        if self.sip_client:
            self.sip_client.stop()

        if self.headset:
            self.headset.stop()

        cfg = self.settings
        cfg.geometry = self.saveGeometry()
        cfg.window_state = self.saveState()

        cfg.save_indexes((self.stackedWidget,))
        cfg.save_indexes(self._calllist_combos)
        cfg.save_selected_id(self.buttonGroup_kontakte)

        cfg.save_widget_states(self._splitters)
        cfg.save_widget_states(self._tables, getter=lambda w: w.horizontalHeader().saveState())
        cfg.password = self.password if cfg.save_password else None

        cfg.sync()
        super().closeEvent(ev)

    def _format_funckey(self, key: FunctionKey, max_name_len: int = 0) -> str:
        number = f"({key.internalPhoneNumber})" if key.internalPhoneNumber else "    "
        h = key.imageHash or key.userState.avatarHash
        avatar = "🖼️" if h else ""
        doNotDisturbSetting = " DND" if key.userState.doNotDisturbSetting else ""
        max_name_len = max(max_name_len, len(key.name))
        return f"{avatar:<3}{key.position:>2}-{key.name:<{max_name_len}} {number} {key.type} {key.state} {key.userState.telephonyState} {key.userState.chatPresence}{doNotDisturbSetting}"

    def _format_groups(self, groups: list[GroupSetting]) -> str:
        return "\n".join(self._format_group(group) for group in groups)

    def _format_group(self, group: GroupSetting) -> str:
        numbers = ", ".join([n.number for n in group.phoneNumbers])
        return f"group {group.name}, numbers {numbers} ({"logged in" if group.loggedOn else "not logged in"})"


def main():
    logging.info(f"STARTING LyperraClient {VERSION}")

    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("de.truwo.LyperraClient")

    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet("""
        QToolButton:checked {
            background-color: #F59C00;
        }
    """)

    ui = LyperraClient()
    ui.show()

    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)
    with loop:
        loop.run_forever()


if __name__ == "__main__":
    main()
