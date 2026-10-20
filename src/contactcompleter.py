# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import asyncio
from PySide6 import QtCore, QtWidgets

from restclient import RestClient
from rest_types import ContactSummary


class ContactLineEditCompleter(QtCore.QObject):
    contact_selected = QtCore.Signal(str)

    def __init__(
        self,
        line_edit: QtWidgets.QLineEdit,
        rest_client: RestClient,
        *,
        delay_ms: int = 300,
        min_chars: int = 2,
        max_results: int = 20,
        parent=None,
    ):
        super().__init__(parent)
        self.line_edit = line_edit
        self.rest_client = rest_client
        self.min_chars = min_chars
        self.max_results = max_results

        self._number_by_display: dict[str, str] = {}
        self._search_task: asyncio.Task | None = None

        self.model = QtCore.QStringListModel(self)
        self.completer = QtWidgets.QCompleter(self.model, self.line_edit)
        self.completer.setCaseSensitivity(QtCore.Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(QtCore.Qt.MatchFlag.MatchContains)
        self.completer.setCompletionMode(
            QtWidgets.QCompleter.CompletionMode.UnfilteredPopupCompletion
        )
        self.line_edit.setCompleter(self.completer)
        self._completer_just_activated = False
        self.completer.activated[str].connect(self._on_completion_activated)

        self._debounce_timer = QtCore.QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(delay_ms)
        self._debounce_timer.timeout.connect(self._start_search)

        self.line_edit.textEdited.connect(self._on_text_edited)

    def _on_text_edited(self, text: str):
        text = text.strip()
        if len(text) < self.min_chars:
            self._debounce_timer.stop()
            if self._search_task and not self._search_task.done():
                self._search_task.cancel()
            self.model.setStringList([])
            return
        self._debounce_timer.start()

    def _start_search(self):
        text = self.line_edit.text().strip()
        if len(text) < self.min_chars:
            return
        if self._search_task and not self._search_task.done():
            self._search_task.cancel()
        self._search_task = asyncio.ensure_future(self._search(text))

    async def _search(self, text: str):
        try:
            data = await asyncio.to_thread(
                self.rest_client.get_contacts,
                search_terms=text,
                pagesize=self.max_results,
            )
        except asyncio.CancelledError:
            raise
        except Exception as ex:
            print(f"contact search failed: {ex}")
            return

        self._number_by_display.clear()
        display_names = []
        for c in data.contacts:
            display = self._display_name(c)
            primary_number = self._number_of_contacts(c)
            if primary_number:
                self._number_by_display[display] = primary_number
                display_names.append(display)

        self.model.setStringList(display_names)
        self.completer.complete()

    def _display_name(self, contact: ContactSummary) -> str:
        v = contact.summaryValues
        return " ".join(v)

    def _number_of_contacts(self, contact: ContactSummary) -> str:
        pnv = contact.phoneNumberValues
        av = contact.additionalValues
        inum = av.get("INTERNAL_NUMBER") or ""
        enum = av.get("EXTERNAL_NUMBER") or ""
        nums = [num for num in pnv + [inum, enum] if num]
        return nums[0] if nums else ""

    def _on_completion_activated(self, text: str):
        self._completer_just_activated = True
        QtCore.QTimer.singleShot(0, self._reset_activated_flag)
        contact = self._number_by_display.get(text)
        if contact:
            self.contact_selected.emit(contact)

    def _reset_activated_flag(self):
        self._completer_just_activated = False

    def consume_completer_activation(self) -> bool:
        if self._completer_just_activated:
            self._completer_just_activated = False
            return True
        return False
