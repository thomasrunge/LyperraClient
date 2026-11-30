# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import uuid
from dataclasses import dataclass
from typing import Callable

from PySide6.QtCore import QObject, QItemSelection, Qt, Signal
from PySide6.QtWidgets import QDialogButtonBox

from rest_types import Attribute, Block, Contact, DisplayKey, Tag
from restclient import AddressBook, RestClient

_I18N = "de.vertico.starface.addressbook"


@dataclass(frozen=True)
class _Field:
    """Verknüpft ein Attribut eines STARFACE-Kontakts mit einem Eingabefeld der Oberfläche."""
    block: str
    display_key: DisplayKey
    name: str
    label: str                      # Suffix für i18nDisplayName
    widget: str                     # Suffix von lineEdit_kontakt_* / toolButton_kontakt_*
    userdata_key: str | None = None # gesetzt, wenn es einen zugehörigen toolButton gibt
    shortdial: bool = False

    def matches(self, block_name: str | None, attr: Attribute) -> bool:
        if block_name != self.block or attr.displayKey != self.display_key:
            return False
        # USER_DEFINED ist mehrdeutig, dort entscheidet der Attributname
        return self.display_key != DisplayKey.USER_DEFINED or attr.name == self.name

    def to_attribute(self, value: str) -> Attribute:
        return Attribute(
            displayKey=self.display_key,
            name=self.name,
            value=value,
            additionalValues={"SHORTDIAL": ""} if self.shortdial else None,
            i18nDisplayName=f"{_I18N}.line.label_{self.label}",
        )


def _new_block(name: str) -> Block:
    return Block(name=name, resourceKey=f"{_I18N}.block.label_{name}", attributes=[])


_FIELDS: tuple[_Field, ...] = (
    _Field("contact", DisplayKey.NAME, "firstname", "firstname", "vorname"),
    _Field("contact", DisplayKey.SURNAME, "familyname", "lastname", "nachname"),
    _Field("contact", DisplayKey.COMPANY, "company", "company", "firma"),
    _Field("address", DisplayKey.USER_DEFINED, "street", "street", "strasse"),
    _Field("address", DisplayKey.POSTAL_CODE, "postcode", "zipcode", "plz"),
    _Field("address", DisplayKey.USER_DEFINED, "city", "city", "stadt"),
    _Field("address", DisplayKey.USER_DEFINED, "state", "state", "bundesland"),
    _Field("telephone", DisplayKey.PHONE_NUMBER, "phone", "telephonenumber", "rufnummer", "telephone", True),
    _Field("telephone", DisplayKey.MOBILE_PHONE_NUMBER, "mobile", "mobiletelephonenumber", "nummer_mobil", "telephone", True),
    _Field("telephone", DisplayKey.PRIVATE_PHONE_NUMBER, "homephone", "privatetelephonenumber", "nummer_privat", "telephone", True),
    _Field("telephone", DisplayKey.FAX_NUMBER, "fax", "faxtelephonenumber", "nummer_fax", shortdial=True),
    _Field("email", DisplayKey.EMAIL, "e-mail", "email", "email", "e-mail"),
    _Field("email", DisplayKey.URL, "url", "www", "url", "url"),
    _Field("comment", DisplayKey.USER_DEFINED, "comment", "comment", "kommentar"),
)


class ContactManager(QObject):

    log = Signal(str, str)
    contacts_changed = Signal()

    def __init__(self, ui, rest_client: Callable[[], RestClient | None], parent=None):
        super().__init__(parent)
        self._ui = ui
        self._rest_client = rest_client
        self._selected: Contact | None = None

        self._edits = {f: getattr(ui, f"lineEdit_kontakt_{f.widget}") for f in _FIELDS}
        self._buttons = {f: getattr(ui, f"toolButton_kontakt_{f.widget}") for f in _FIELDS if f.userdata_key}

        ui.toolButton_kontakt_add.clicked.connect(self.clear)
        ui.toolButton_kontakt_del.clicked.connect(self._delete)
        ui.buttonBox_kontakt.button(QDialogButtonBox.StandardButton.Save).clicked.connect(self._save)
        ui.tableView_kontakte.selectionModel().selectionChanged.connect(self._on_selection_changed)

    def _set_value(self, field: _Field, value: str) -> None:
        self._edits[field].setText(value)
        if field in self._buttons:
            self._buttons[field].setUserData({field.userdata_key: value})

    def _set_editable(self, editable: bool) -> None:
        for w in self._edits.values():
            w.setEnabled(editable)
        self._ui.toolButton_kontakt_del.setEnabled(editable)
        self._ui.buttonBox_kontakt.setEnabled(editable)

    def clear(self, number: str = "") -> None:
        """Leert die Detailansicht für einen neuen Kontakt, optional mit vorbelegter Rufnummer."""
        self.log.emit("CONTACT", "ADD")
        self._selected = None
        for f in _FIELDS:
            self._set_value(f, "")
        self._ui.lineEdit_kontakt_rufnummer.setText(number or "")
        self._set_editable(True)
        self._ui.lineEdit_kontakt_vorname.setFocus()

    def _on_selection_changed(self, selected: QItemSelection, deselected: QItemSelection) -> None:
        indexes = selected.indexes()
        if not indexes or not indexes[0].isValid():  # Auswahl nur aufgehoben
            return
        contact_id = indexes[0].data(Qt.ItemDataRole.UserRole)
        self._selected = self._rest_client().get_contact(contact_id)

        for f in _FIELDS:
            self._set_value(f, "")
        for block in self._selected.blocks:
            for attr in block.attributes:
                for f in _FIELDS:
                    if f.matches(block.name, attr):
                        self._set_value(f, attr.value or "")
        self._set_editable(self._selected.editable)

    def _save(self) -> None:
        if self._selected is None:
            self._create()
        else:
            self._update()

    def _create(self) -> None:
        ab = AddressBook.PRIVATE if self._ui.pushButton_kontakte_privat.isChecked() else AddressBook.PUBLIC
        rest_client = self._rest_client()
        tag = Tag(**rest_client.get_tag_by_addressbook_type(ab))

        blocks: dict[str, Block] = {}
        for f in _FIELDS:
            block = blocks.setdefault(f.block, _new_block(f.block))
            block.attributes.append(f.to_attribute(self._edits[f].text()))

        contact = Contact(id=str(uuid.uuid4()), editable=True, accountId=0, tags=[tag], blocks=list(blocks.values()))
        self.log.emit("CONTACT", f"NEW {contact.id}")
        created = rest_client.new_contact(contact)
        self.log.emit("CONTACT", f"contact added with ID: {created.id}")
        self.clear()
        self.contacts_changed.emit()

    def _update(self) -> None:
        self.log.emit("CONTACT", f"UPDATE {self._selected.id}")
        matched: set[_Field] = set()
        for block in self._selected.blocks:
            for attr in block.attributes:
                for f in _FIELDS:
                    if f.matches(block.name, attr):
                        attr.value = self._edits[f].text()
                        matched.add(f)

        # Felder, die der Kontakt bisher nicht hatte, als neue Attribute ergänzen
        blocks = {b.name: b for b in self._selected.blocks}
        for f in _FIELDS:
            value = self._edits[f].text()
            if f in matched or not value:
                continue
            if f.block not in blocks:
                blocks[f.block] = _new_block(f.block)
                self._selected.blocks.append(blocks[f.block])
            blocks[f.block].attributes.append(f.to_attribute(value))
            self.log.emit("CONTACT", f"ADD ATTRIBUTE {f.block}/{f.name}")

        self._rest_client().update_contact(self._selected)

    def _delete(self) -> None:
        if self._selected is None:
            return
        self.log.emit("CONTACT", f"DELETE {self._selected.id}")
        self._rest_client().del_contact(self._selected.id)
        self.clear()
        self.contacts_changed.emit()
