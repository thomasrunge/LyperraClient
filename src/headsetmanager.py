import os
import sys
from pathlib import Path

# Unter Windows ab Python 3.8 wird das aktuelle Verzeichnis nicht mehr automatisch
# nach DLLs durchsucht. DLL-Verzeichnisse müssen explizit registriert werden.
if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
    for folder in (Path(__file__).resolve().parent.parent, Path(__file__).resolve().parent):
        if (folder / "hidapi.dll").exists() or (folder / "libhidapi-0.dll").exists():
            try:
                os.add_dll_directory(str(folder))
            except Exception:
                pass

try:
    import hid
except Exception:
    hid = None

import threading
import time
from PySide6.QtCore import QObject, Signal

JABRA_VID = 0x0B0E  # GN Netcom / Jabra
JABRA_PID = 0x1037  # Jabra PRO 935


class HeadsetManager(QObject):
    logger = Signal(str, str)
    hook_short_pressed = Signal()
    hook_long_pressed = Signal()
    mute_toggled = Signal()
    cradle_changed = Signal(bool)

    LONG_PRESS_DURATION = 2.0

    def __init__(self, parent=None):
        super().__init__(parent)
        self.device = None
        self._running = False
        self._thread: threading.Thread | None = None
        self._last_hook = False
        self._last_mute = False
        self._last_cradle = None
        self._hook_press_start: float | None = None
        self._long_press_triggered = False

    def log(self, message: str):
        self.logger.emit("HEADSET", message)

    def connect_device(self) -> bool:
        if hid is None:
            self.device = None
            self.log("Kein 🎧 Treiber (hidapi) verfügbar")
            return False
        try:
            self.device = hid.Device(JABRA_VID, JABRA_PID)
            self._running = True
            self._thread = threading.Thread(target=self._read_loop, daemon=True)
            self._thread.start()
            self.log(f"🎧 verbunden: {self.device.manufacturer} - {self.device.product}")
            return True
        except Exception:
            self.device = None
            self.log("Kein 🎧 gefunden")
            return False

    def _read_loop(self):
        while self._running and self.device:
            try:
                data = self.device.read(64, timeout=100)
            except Exception:
                break

            now = time.time()

            if self._hook_press_start and not self._long_press_triggered:
                if (now - self._hook_press_start) >= self.LONG_PRESS_DURATION:
                    self._long_press_triggered = True
                    self.log(f"hook long pressed (>= {self.LONG_PRESS_DURATION}s)")
                    self.hook_long_pressed.emit()

            if not data:
                continue

            report_id = data[0]

            if report_id == 0x02 and len(data) >= 2:
                val = data[1]
                hook_pressed = bool(val & 0x01 or val & 0x02)
                mute_pressed = bool(val & 0x08)

                if hook_pressed and not self._last_hook:
                    self._hook_press_start = now
                    self._long_press_triggered = False
                    self.log("hook pressed down")
                elif hook_pressed and self._hook_press_start and not self._long_press_triggered:
                    if (now - self._hook_press_start) >= self.LONG_PRESS_DURATION:
                        self._long_press_triggered = True
                        self.log(f"hook long pressed (>= {self.LONG_PRESS_DURATION}s)")
                        self.hook_long_pressed.emit()
                elif not hook_pressed and self._last_hook:
                    if self._hook_press_start and not self._long_press_triggered:
                        duration = now - self._hook_press_start
                        if duration < self.LONG_PRESS_DURATION:
                            self.log(f"hook short pressed ({duration:.2f}s)")
                            self.hook_short_pressed.emit()
                    self._hook_press_start = None
                    self._long_press_triggered = False

                self._last_hook = hook_pressed

                if mute_pressed and not self._last_mute:
                    self.log("mute pressed")
                    self.mute_toggled.emit()
                self._last_mute = mute_pressed

            elif report_id == 0x05 and len(data) >= 8:
                if data[5] == 0x0D:
                    dock_state = data[6]
                    if dock_state == 0x02 and self._last_cradle != "undocked":
                        self._last_cradle = "undocked"
                        self.log("cradle undocked")
                        self.cradle_changed.emit(True)
                    elif dock_state == 0x01 and self._last_cradle != "docked":
                        self._last_cradle = "docked"
                        self.log("cradle docked")
                        self.cradle_changed.emit(False)

    def set_ringing(self, ringing: bool, with_sound: bool = True):
        if self.device:
            try:
                self.log(f"set ringing: {ringing} (sound={with_sound})")
                if ringing:
                    cmd = bytes([0x02, 0x04, 0x00]) if with_sound else bytes([0x02, 0x08, 0x00])
                else:
                    cmd = bytes([0x02, 0x00, 0x00])
                self.device.write(cmd)
            except Exception as e:
                self.log(f"Fehler bei set_ringing: {e}")

    def set_off_hook(self, off_hook: bool):
        if self.device:
            try:
                self.log(f"set off hook: {off_hook}")
                cmd = bytes([0x02, 0x01, 0x00]) if off_hook else bytes([0x02, 0x00, 0x00])
                self.device.write(cmd)
            except Exception as e:
                self.log(f"Fehler bei set_off_hook: {e}")

    def set_idle(self):
        if self.device:
            try:
                self.device.write(bytes([0x02, 0x00, 0x00]))
            except Exception:
                pass

    def stop(self):
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
            self._thread = None
        if self.device:
            try:
                self.set_idle()
                self.device.close()
                self.log("closed.")
            except Exception:
                pass
            self.device = None
