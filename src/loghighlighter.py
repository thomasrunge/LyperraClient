# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import zlib

from PySide6 import QtCore, QtGui


class LogHighlighter(QtGui.QSyntaxHighlighter):
    """Färbt Logzeilen der Form '{Zeitstempel} {TAG}: {Nachricht}' ein."""

    TAG_COLORS = {
        "ERROR": "#d32f2f",
        "SESSION": "#1976d2",
        "AUDIO": "#388e3c",
        "SIP-AUDIO": "#7b1fa2",
        "PHONE": "#f57c00",
        "CACHE": "#757575",
    }
    # Farben für alle übrigen Tags, Auswahl stabil über CRC32 des Tags
    PALETTE = (
        "#0097a7", "#5d4037", "#c2185b", "#00796b",
        "#303f9f", "#afb42b", "#e64a19", "#512da8",
    )
    ERROR_COLOR = "#d32f2f"
    WARN_COLOR = "#ef6c00"
    TIMESTAMP_COLOR = "#9e9e9e"

    _rx = QtCore.QRegularExpression(r"^(\S+) ([A-Za-z0-9_\-\.]+): ")

    def __init__(self, document: QtGui.QTextDocument):
        super().__init__(document)
        self._ts_fmt = QtGui.QTextCharFormat()
        self._ts_fmt.setForeground(QtGui.QColor(self.TIMESTAMP_COLOR))
        self._tag_fmts: dict[str, QtGui.QTextCharFormat] = {}
        self._error_fmt = QtGui.QTextCharFormat()
        self._error_fmt.setForeground(QtGui.QColor(self.ERROR_COLOR))
        self._warn_fmt = QtGui.QTextCharFormat()
        self._warn_fmt.setForeground(QtGui.QColor(self.WARN_COLOR))

    def _tag_color(self, tag: str) -> str:
        color = self.TAG_COLORS.get(tag)
        if color:
            return color
        upper = tag.upper()
        if "ERR" in upper or "FAIL" in upper:
            return self.ERROR_COLOR
        if "WARN" in upper:
            return self.WARN_COLOR
        return self.PALETTE[zlib.crc32(tag.encode()) % len(self.PALETTE)]

    def _tag_format(self, tag: str) -> QtGui.QTextCharFormat:
        fmt = self._tag_fmts.get(tag)
        if fmt is None:
            fmt = QtGui.QTextCharFormat()
            fmt.setForeground(QtGui.QColor(self._tag_color(tag)))
            fmt.setFontWeight(QtGui.QFont.Weight.Bold)
            self._tag_fmts[tag] = fmt
        return fmt

    def highlightBlock(self, text: str) -> None:
        if text.startswith("─"):
            self.setFormat(0, len(text), self._ts_fmt)
            return

        m = self._rx.match(text)
        if not m.hasMatch():
            return

        tag = m.captured(2)
        self.setFormat(0, m.capturedLength(1), self._ts_fmt)
        self.setFormat(m.capturedStart(2), m.capturedLength(2), self._tag_format(tag))

        color = self._tag_color(tag)
        if color == self.ERROR_COLOR:
            self.setFormat(m.capturedEnd(0), len(text) - m.capturedEnd(0), self._error_fmt)
        elif color == self.WARN_COLOR:
            self.setFormat(m.capturedEnd(0), len(text) - m.capturedEnd(0), self._warn_fmt)
