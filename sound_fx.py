from __future__ import annotations

import math
import os
import struct
import tempfile
import wave
from pathlib import Path

try:
    import winsound
except ImportError:
    winsound = None  # type: ignore[assignment]


class SoundFX:
    """Generates and plays lightweight retro plastic click & victory sounds."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._cache_dir = Path(tempfile.gettempdir()) / "AppXepHinh_sfx"
        self._slide_path = self._cache_dir / "plastic_click.wav"
        self._win_path = self._cache_dir / "victory_chime.wav"
        self._ensure_wav_files()

    def _ensure_wav_files(self) -> None:
        try:
            self._cache_dir.mkdir(parents=True, exist_ok=True)
            if not self._slide_path.exists():
                self._write_slide_wav(self._slide_path)
            if not self._win_path.exists():
                self._write_win_wav(self._win_path)
        except OSError:
            pass

    @staticmethod
    def _write_slide_wav(path: Path) -> None:
        sample_rate = 22050
        duration = 0.032  # crisp 32ms ABS plastic snap
        n_samples = int(sample_rate * duration)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            env = math.exp(-t * 145.0)
            # Dual resonant modes simulating hollow plastic tile tap
            sig = (
                0.62 * math.sin(2.0 * math.pi * 1050.0 * t)
                + 0.38 * math.sin(2.0 * math.pi * 2280.0 * t + 0.4)
            )
            val = int(max(-1.0, min(1.0, sig * env * 0.45)) * 32767)
            frames += struct.pack("<h", val)

        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(bytes(frames))

    @staticmethod
    def _write_win_wav(path: Path) -> None:
        sample_rate = 22050
        notes = [
            (523.25, 0.10),  # C5
            (659.25, 0.10),  # E5
            (783.99, 0.10),  # G5
            (1046.50, 0.26),  # C6
        ]
        frames = bytearray()
        for freq, dur in notes:
            n_samples = int(sample_rate * dur)
            for i in range(n_samples):
                t = i / sample_rate
                env = math.exp(-t * 6.5) * min(1.0, t / 0.008)
                sig = (
                    0.70 * math.sin(2.0 * math.pi * freq * t)
                    + 0.20 * math.sin(2.0 * math.pi * freq * 2.0 * t)
                    + 0.10 * math.sin(2.0 * math.pi * freq * 3.0 * t)
                )
                val = int(max(-1.0, min(1.0, sig * env * 0.40)) * 32767)
                frames += struct.pack("<h", val)

        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(bytes(frames))

    def play_slide(self) -> None:
        if not self.enabled or winsound is None:
            return
        if os.path.exists(self._slide_path):
            winsound.PlaySound(
                str(self._slide_path),
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )

    def play_win(self) -> None:
        if not self.enabled or winsound is None:
            return
        if os.path.exists(self._win_path):
            winsound.PlaySound(
                str(self._win_path),
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
