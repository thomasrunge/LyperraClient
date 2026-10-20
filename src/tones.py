# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from enum import Enum
from pathlib import Path
import math
import os
import shutil
import struct
import wave

from PySide6 import QtCore


class ToneType(str, Enum):
    RING_TONE = "ringtone.wav"
    ON_HOOK = "on_hook.wav"
    OFF_HOOK = "off_hook.wav"
    RING_BACK = "ring_back.wav"
    CONFERENCE_LEAVE = "conference_leave.wav"
    CONFERENCE_JOIN = "conference_join.wav"
    CHAT_TONE = "chattone.wav"
    TESTTONE = "testtone.wav"
    DTMF_0 = "dtmf_0.wav"
    DTMF_1 = "dtmf_1.wav"
    DTMF_2 = "dtmf_2.wav"
    DTMF_3 = "dtmf_3.wav"
    DTMF_4 = "dtmf_4.wav"
    DTMF_5 = "dtmf_5.wav"
    DTMF_6 = "dtmf_6.wav"
    DTMF_7 = "dtmf_7.wav"
    DTMF_8 = "dtmf_8.wav"
    DTMF_9 = "dtmf_9.wav"
    DTMF_STAR = "dtmf_star.wav"
    DTMF_POUND = "dtmf_pound.wav"


class ToneManager:
    _instance: "ToneManager | None" = None

    DEFAULT_SAMPLE_RATE = 8000
    PCM_MAX_AMPLITUDE = 32767
    FADE_DURATION_RATIO = 0.01  # 10ms at 8kHz

    DTMF_FREQ = {
        "1": (697, 1209), "2": (697, 1336), "3": (697, 1477),
        "4": (770, 1209), "5": (770, 1336), "6": (770, 1477),
        "7": (852, 1209), "8": (852, 1336), "9": (852, 1477),
        "*": (941, 1209), "0": (941, 1336), "#": (941, 1477),
    }

    DTMF_CHAR_NAMES = {"*": "star", "#": "pound"}

    def __init__(self):
        ToneManager._instance = self
        locations = QtCore.QStandardPaths.standardLocations(
            QtCore.QStandardPaths.StandardLocation.AppDataLocation
        )
        base_dir = Path(locations[0])
        self._tones_dir = base_dir / "tones"
        self._tones_dir.mkdir(parents=True, exist_ok=True)
        self._ringtones_dir = base_dir / "ringtones"
        self._ringtones_dir.mkdir(parents=True, exist_ok=True)
        self._ensure_sound_cache()

    @classmethod
    def instance(cls) -> "ToneManager":
        if cls._instance is None:
            raise RuntimeError("ToneManager not running!")
        return cls._instance

    def get_tone_path(self, ttype: ToneType) -> Path:
        return self._tones_dir / ttype.value

    def _ensure_sound_cache(self) -> None:
        for digit in "0123456789*#":
            name = self.DTMF_CHAR_NAMES.get(digit, digit)
            path = self._tones_dir / f"dtmf_{name}.wav"
            if not path.exists():
                self.write_dtmf_wav(path, digit)

        tone_specs = [
            (ToneType.CONFERENCE_JOIN, self.write_tone_sequence_wav, ([(880.0, None), (1175.0, None)],), {}),
            (ToneType.CONFERENCE_LEAVE, self.write_tone_sequence_wav, ([(1175.0, None), (880.0, None)],), {}),
            (ToneType.RING_BACK, self.write_tone_wav, (), {"frequency": 425.0}),
            (ToneType.OFF_HOOK, self.write_tone_wav, (), {"frequency": 880.0, "duration_ms": 100, "amplitude": 0.32}),
            (ToneType.ON_HOOK, self.write_tone_wav, (), {"frequency": 440.0, "duration_ms": 130, "amplitude": 0.30}),
            (ToneType.TESTTONE, self.write_test_sequence_wav, (), {}),
            (ToneType.RING_TONE, self.write_ringtone_wav, (), {}),
            (ToneType.CHAT_TONE, self.write_tone_sequence_wav, ([(880.0, None), (1175.0, None)],), {"duration_ms": 90, "gap_ms": 35, "amplitude": 0.28},),
        ]

        for tone_type, generator_fn, args, kwargs in tone_specs:
            path = self._tones_dir / tone_type.value if hasattr(tone_type, "value") else self._tones_dir / tone_type
            if not path.exists():
                generator_fn(path, *args, **kwargs)

    def _generate_tone_samples(
        self,
        f1: float,
        f2: float | None = None,
        duration_ms: int = 1000,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        amplitude: float = 0.35,
    ) -> list[int]:
        n = int(sample_rate * duration_ms / 1000)
        fade = int(self.FADE_DURATION_RATIO * sample_rate)
        samples = []
        is_dual = f2 is not None

        for i in range(n):
            t = i / sample_rate
            env = 1.0
            if i < fade:
                env = i / fade
            elif i > n - fade:
                env = (n - i) / fade

            if is_dual:
                val = amplitude * env * 0.5 * (math.sin(2 * math.pi * f1 * t) + math.sin(2 * math.pi * f2 * t))
            else:
                val = amplitude * env * math.sin(2 * math.pi * f1 * t)

            samples.append(int(max(-1.0, min(1.0, val)) * self.PCM_MAX_AMPLITUDE))
        return samples

    def _write_wav(self, path: Path, samples: list[int], sample_rate: int) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(path), "w") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sample_rate)
            w.writeframes(b"".join(struct.pack("<h", s) for s in samples))
        return path

    def write_tone_wav(
        self,
        path: Path,
        frequency: float = 425.0,
        duration_ms: int = 1000,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        amplitude: float = 0.35,
    ) -> Path:
        samples = self._generate_tone_samples(
            f1=frequency,
            duration_ms=duration_ms,
            sample_rate=sample_rate,
            amplitude=amplitude,
        )
        return self._write_wav(path, samples, sample_rate)

    def write_dtmf_wav(
        self,
        path: Path,
        digit: str,
        duration_ms: int = 160,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        amplitude: float = 0.35,
    ) -> Path:
        digit = digit.strip()
        if digit not in self.DTMF_FREQ:
            raise ValueError(f"invalid DTMF digit: {digit!r}")
        f1, f2 = self.DTMF_FREQ[digit]
        samples = self._generate_tone_samples(
            f1=f1,
            f2=f2,
            duration_ms=duration_ms,
            sample_rate=sample_rate,
            amplitude=amplitude,
        )
        return self._write_wav(path, samples, sample_rate)

    def write_tone_sequence_wav(
        self,
        path: Path,
        freqs: list[tuple[float, float | None]],
        duration_ms: int = 120,
        gap_ms: int = 40,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        amplitude: float = 0.35,
    ) -> Path:
        samples: list[int] = []
        gap_samples = [0] * int(sample_rate * gap_ms / 1000)

        for fi, (f1, f2) in enumerate(freqs):
            tone_samples = self._generate_tone_samples(
                f1=f1,
                f2=f2,
                duration_ms=duration_ms,
                sample_rate=sample_rate,
                amplitude=amplitude,
            )
            samples.extend(tone_samples)
            if fi < len(freqs) - 1:
                samples.extend(gap_samples)

        return self._write_wav(path, samples, sample_rate)

    def write_ringtone_wav(
        self,
        path: Path,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        amplitude: float = 0.35,
    ) -> Path:
        pattern_ms = (400, 200, 400, 2000)
        f1, f2 = 440.0, 480.0
        samples: list[int] = []

        for index, duration_ms in enumerate(pattern_ms):
            if index % 2 != 0:
                silence_count = int(sample_rate * duration_ms / 1000)
                samples.extend([0] * silence_count)
            else:
                tone_samples = self._generate_tone_samples(
                    f1=f1,
                    f2=f2,
                    duration_ms=duration_ms,
                    sample_rate=sample_rate,
                    amplitude=amplitude,
                )
                samples.extend(tone_samples)

        return self._write_wav(path, samples, sample_rate)

    def write_test_sequence_wav(
        self,
        path: Path,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        amplitude: float = 0.18,
    ) -> Path:
        phrase: tuple[int | None, ...] = (
            60, 65, 72, 76, 79, 76, 72, 65, None,
            65, 72, 76, 79, None, None, None,
        )
        slot_n = int(sample_rate * 125 / 1000)
        attack_n = max(1, int(sample_rate * 3 / 1000))
        hold_n = int(sample_rate * 66 / 1000)
        tau_n = sample_rate * 14 / 1000
        cycles = 3
        samples = [0.0] * (cycles * len(phrase) * slot_n)

        for cycle in range(cycles):
            transpose = -1 if cycle == cycles - 1 else 0
            for index, midi in enumerate(phrase):
                if midi is None:
                    continue
                gain = 1.0 if transpose == 0 else max(0.0, 1.0 - index * 0.8 / 12)
                freq = 440.0 * 2 ** ((midi + transpose - 69) / 12)
                onset = (cycle * len(phrase) + index) * slot_n
                level = amplitude * gain
                for i in range(slot_n):
                    if i < attack_n:
                        env = i / attack_n
                    elif i < hold_n:
                        env = 1.0
                    else:
                        env = math.exp(-(i - hold_n) / tau_n)
                    t = i / sample_rate
                    samples[onset + i] += level * env * math.sin(2 * math.pi * freq * t)

        pcm = [int(max(-1.0, min(1.0, s)) * self.PCM_MAX_AMPLITUDE) for s in samples]
        return self._write_wav(path, pcm, sample_rate)

    def copy_tones(self, tone_paths: list[str]) -> None:
        for tone_path in tone_paths:
            shutil.copy(tone_path, self._ringtones_dir)

    def get_tones(self) -> list[Path]:
        # how to find them on MacOS?
        paths = list(self._ringtones_dir.glob("*.wav"))
        for env in ("ProgramW6432", "PROGRAMFILES", "PROGRAMFILES(X86)"):
            if env in os.environ:
                env_path = Path(os.environ[env]) / "STARFACE" / "WinApp" / "ringtones"
                if env_path.is_dir():
                    paths.extend(env_path.glob("*.wav"))
        return paths
