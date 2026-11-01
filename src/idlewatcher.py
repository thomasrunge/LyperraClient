# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import ctypes
from PySide6.QtCore import QObject, QTimer, Signal


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint),
        ("dwTime", ctypes.c_uint),
    ]


class WindowsIdleWatcher(QObject):
    idle_changed = Signal(bool)

    def __init__(
        self,
        idle_threshold_seconds: int = 300,
        check_interval_ms: int = 1000,
        parent: QObject | None = None,
    ):
        super().__init__(parent)
        self._idle_threshold_ms: int = idle_threshold_seconds * 1000
        self._is_idle: bool = False

        self._timer = QTimer(self)
        self._timer.setInterval(check_interval_ms)
        self._timer.timeout.connect(self._check_idle_state)

    @property
    def is_idle(self) -> bool:
        return self._is_idle

    def set_idle_threshold(self, seconds: int) -> None:
        self._idle_threshold_ms = max(1, seconds) * 1000

    def start(self) -> None:
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def get_idle_time_seconds(self) -> float:
        lii = LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(LASTINPUTINFO)

        if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
            millis_since_boot = ctypes.windll.kernel32.GetTickCount()
            elapsed_ms = (millis_since_boot - lii.dwTime) & 0xFFFFFFFF
            return elapsed_ms / 1000.0
        return 0.0

    def _check_idle_state(self) -> None:
        idle_seconds = self.get_idle_time_seconds()
        currently_idle = (idle_seconds * 1000) >= self._idle_threshold_ms

        if currently_idle != self._is_idle:
            self._is_idle = currently_idle
            self.idle_changed.emit(self._is_idle)
