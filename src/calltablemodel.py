# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6 import QtCore, QtGui
from PySide6.QtCore import Qt, QLocale, QDateTime

from uci_types import CallList, CallListEntryDirection

from datetime import datetime
import phonenumbers
from phonenumbers import geocoder


class CallTableModel(QtCore.QAbstractTableModel):

    more_data_request = QtCore.Signal(int)

    ICON_MAPPING = {
        "OUTBOUNDANSWERED": "call_made",
        "OUTBOUNDMISSED": "call_missed_outgoing",
        "INBOUNDANSWERED": "call_received",
        "INBOUNDMISSED": "call_missed",
    }

    def __init__(self):
        super(self.__class__, self).__init__()
        self.calllist: CallList | None = None
        self.columns = ("Anrufer", "Zeitpunkt", "Status", "Dauer")
        self.column_count = len(self.columns)
        self.row_count = 0
        self._waiting_for_data = False

        self.icon_mapping = {}
        for key in self.ICON_MAPPING:
            icon = QtGui.QIcon(f":/SF/{self.ICON_MAPPING[key]}.svg")
            self.icon_mapping[key] = icon

    def flags(self, index):
        flags = super().flags(index)
        if index.isValid():
            flags |= Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        return flags

    def headerData(self, index, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            if orientation == Qt.Orientation.Horizontal:
                if 0 <= index < self.column_count:
                    return self.columns[index]

    def addData(self, calllist: CallList):
        self.beginResetModel()
        if not self.calllist:
            self.calllist = calllist
        else:
            self.calllist.entries.extend(calllist.entries)
        self.row_count = self.calllist.totalCount
        self.endResetModel()
        self._waiting_for_data = False

    def clearData(self):
        self.beginResetModel()
        self.calllist = None
        self.row_count = 0
        self.endResetModel()

    def data(self, index: QtCore.QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        if role == Qt.ItemDataRole.DisplayRole:
            if index.row() >= len(self.calllist.entries):
                if index.column() == 0:
                    if not self._waiting_for_data:
                        self._waiting_for_data = True
                        self.more_data_request.emit(index.row())
                    return "⏳"
                return None

            entry = self.calllist.entries[index.row()]
            if index.column() == 0:
                if entry.direction == CallListEntryDirection.INBOUND:
                    return (entry.callDescription, entry.callerNumber)
                else:
                    return (entry.callDescription, entry.calledNumber)
            elif index.column() == 1:
                return self._format_datetime_locale(entry.startTime)
            elif index.column() == 3:
                return self._format_seconds(entry.duration)

        if index.row() >= len(self.calllist.entries):
            return None

        if role == Qt.ItemDataRole.ToolTipRole:
            if index.column() == 0:
                entry = self.calllist.entries[index.row()]
                if entry.direction == CallListEntryDirection.INBOUND:
                    number = entry.callerNumber
                else:
                    number = entry.calledNumber
                pn = phonenumbers.parse(number, "DE")
                return geocoder.description_for_number(pn, "de")

        if role == Qt.ItemDataRole.DecorationRole:
            if index.column() == 2:
                entry = self.calllist.entries[index.row()]
                key = entry.direction.value+entry.result.value
                return self.icon_mapping.get(key, None)

        if role == Qt.ItemDataRole.UserRole:
            return self.calllist.entries[index.row()]

        return None

    def rowCount(self, parent=QtCore.QModelIndex()):
        return self.row_count

    def columnCount(self, parent=QtCore.QModelIndex()):
        return self.column_count

    def _format_seconds(self, total_seconds: int) -> str:
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours}h {minutes}m {seconds}s"

    def _format_datetime_locale(self, dt: datetime) -> str:
        qdt = QDateTime(dt)
        loc = QLocale.system()
        return loc.toString(qdt, QLocale.FormatType.NarrowFormat)
