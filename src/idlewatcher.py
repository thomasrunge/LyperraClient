# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import ctypes
import logging
import os
import shutil
import subprocess
import sys
from PySide6.QtCore import QObject, QTimer, Signal


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint),
        ("dwTime", ctypes.c_uint),
    ]


class IdleWatcher(QObject):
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

        self._idle_detector = None
        if sys.platform == "win32":
            self._idle_detector = self.get_idle_time_seconds_win32()
        elif self._is_x11() and self._is_xprintidle_installed():
            self._idle_detector = self.get_idle_time_seconds_x11()

        if self.is_supported_platform():
            self._timer = QTimer(self)
            self._timer.setInterval(check_interval_ms)
            self._timer.timeout.connect(self._check_idle_state)

    @property
    def is_idle(self) -> bool:
        return self._is_idle

    def is_supported_platform(self) -> bool:
        return self._idle_detector is not None

    def set_idle_threshold(self, seconds: int) -> None:
        self._idle_threshold_ms = max(1, seconds) * 1000

    def start(self) -> None:
        if hasattr(self, "_timer"):
            self._timer.start()
        else:
            logging.warning("Idle watcher is not available on this platform")

    def stop(self) -> None:
        if hasattr(self, "_timer"):
            self._timer.stop()

    def _is_x11(self) -> bool:
        session = os.environ.get("XDG_SESSION_TYPE", "").lower()
        if session:
            return session == "x11"
        return bool(os.environ.get("DISPLAY")) and not os.environ.get("WAYLAND_DISPLAY")

    def _is_xprintidle_installed(self) -> bool:
        if shutil.which("xprintidle"):
            return True
        logging.warning("Install xprintidle to use idle watcher")
        return False

    def get_idle_time_seconds_win32(self) -> float:
        lii = LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(LASTINPUTINFO)

        if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
            millis_since_boot = ctypes.windll.kernel32.GetTickCount()
            elapsed_ms = (millis_since_boot - lii.dwTime) & 0xFFFFFFFF
            return elapsed_ms / 1000.0
        return 0.0

    def get_idle_time_seconds_x11(self) -> float:
        try:
            output = subprocess.check_output(["xprintidle"], text=True).strip()
            return int(output) / 1000.0
        except (subprocess.CalledProcessError, FileNotFoundError, ValueError):
            return 0.0

    def _check_idle_state(self) -> None:
        if sys.platform == "win32":
            idle_seconds = self.get_idle_time_seconds_win32()
        elif self._is_x11():
            idle_seconds = self.get_idle_time_seconds_x11()
        else:
            idle_seconds = 0.0

        currently_idle = (idle_seconds * 1000) >= self._idle_threshold_ms

        if currently_idle != self._is_idle:
            self._is_idle = currently_idle
            self.idle_changed.emit(self._is_idle)
