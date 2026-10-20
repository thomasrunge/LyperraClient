# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6 import QtCore, QtGui
from PySide6.QtCore import Qt

from rest_types import ContactList


class AddressBookTableModel(QtCore.QAbstractTableModel):

    more_data_request = QtCore.Signal(int)

    def __init__(self):
        super(self.__class__, self).__init__()
        self.contactlist: ContactList | None = None
        self.columns = ["Name", "Vorname", "Firma", "Nummer"]
        self.column_count = len(self.columns)
        self.row_count = 0
        self._waiting_for_data = False
        self.icon = QtGui.QIcon()
        self.icon.addFile(u":/SF/call.svg", QtCore.QSize(), QtGui.QIcon.Mode.Normal, QtGui.QIcon.State.Off)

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

    def add_data(self, contactlist: ContactList):
        self.beginResetModel()
        if not self.contactlist:
            self.contactlist = contactlist
        else:
            self.contactlist.contacts.extend(contactlist.contacts)
            self.contactlist.metadata = contactlist.metadata

        metadata = contactlist.metadata
        if metadata.page >= metadata.totalPages:
            self.row_count = len(self.contactlist.contacts)
        else:
            self.row_count = metadata.pagesize * metadata.totalPages

        self.endResetModel()
        self._waiting_for_data = False

    def clear_data(self):
        self.beginResetModel()
        self.contactlist = None
        self.row_count = 0
        self.endResetModel()

    def data(self, index: QtCore.QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        if index.row() >= len(self.contactlist.contacts):
            metadata = self.contactlist.metadata
            if metadata.page < metadata.totalPages:
                if index.column() == 0:
                    if not self._waiting_for_data:
                        self._waiting_for_data = True
                        self.more_data_request.emit(metadata.page+1)
                    return "⏳"
            return None

        if role == Qt.ItemDataRole.DisplayRole:
            if index.column() == 0:
                return self.contactlist.contacts[index.row()].summaryValues[0]
            elif index.column() == 1:
                return self.contactlist.contacts[index.row()].summaryValues[1]
            elif index.column() == 2:
                return self.contactlist.contacts[index.row()].summaryValues[2]
            elif index.column() == 3:
                pnv = self.contactlist.contacts[index.row()].phoneNumberValues
                av = self.contactlist.contacts[index.row()].additionalValues
                inum = av.get("INTERNAL_NUMBER") or ""
                enum = av.get("EXTERNAL_NUMBER") or ""
                nums = [num for num in pnv+[inum, enum] if num]
                return nums[0] if nums else ""

        if role == Qt.ItemDataRole.DecorationRole:
            if index.column() == 3:
                return self.icon

        if role == Qt.ItemDataRole.ToolTipRole:
            pnv = self.contactlist.contacts[index.row()].phoneNumberValues
            av = self.contactlist.contacts[index.row()].additionalValues
            inum = av.get("INTERNAL_NUMBER") or ""
            enum = av.get("EXTERNAL_NUMBER") or ""
            nums = [num for num in pnv + [inum, enum] if num]
            return ",".join(nums)

        if role == Qt.ItemDataRole.UserRole:
            return self.contactlist.contacts[index.row()].id

        return None

    def rowCount(self, parent=QtCore.QModelIndex()):
        return self.row_count

    def columnCount(self, parent=QtCore.QModelIndex()):
        return self.column_count
