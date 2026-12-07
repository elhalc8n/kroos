"""Cross-platform local text-to-speech using Piper TTS (Windows, macOS, Linux)."""

from __future__ import annotations

import platform
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from kroos.config import KroosConfig


CURRENT_OS = platform.system().lower()


def _clean_for_speech(text: str) -> str:
    """Strip markdown symbols and URLs so spoken output sounds natural."""
    cleaned = re.sub(r"```[\s\S]*?```", " ", text)
    cleaned = re.sub(r"`([^`]+)`", r"\1", cleaned)
    cleaned = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", cleaned)
    cleaned = re.sub(r"https?://\S+", "tautan", cleaned)
    cleaned = re.sub(r"[*_]+", "", cleaned)
    cleaned = re.sub(r"[#>]+", " ", cleaned)
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _play_wav_sounddevice(wav_path: Path) -> None:
    import numpy as np
    import sounddevice as sd

    with wave.open(str(wav_path), "rb") as wf:
        sample_rate = wf.getframerate()
        channels = wf.getnchannels()
        frames = wf.readframes(wf.getnframes())
    audio = np.frombuffer(frames, dtype=np.int16)
    if channels > 1:
        audio = audio.reshape(-1, channels)
    sd.play(audio, samplerate=sample_rate)
    sd.wait()


class KroosVoice:
    """Synthesizes Indonesian speech locally via Piper TTS across Linux, Windows, and macOS."""

    def __init__(self, config: KroosConfig) -> None:
        self.config = config
        self._voice = None

    def player_backend(self) -> str | None:
        if CURRENT_OS == "windows":
            return "winsound"
        if CURRENT_OS == "darwin" and shutil.which("afplay"):
            return "afplay"
        for candidate in ("paplay", "aplay"):
            if shutil.which(candidate):
                return candidate
        try:
            import sounddevice  # noqa: F401

            return "sounddevice"
        except Exception:
            return None

    # Backward-compatible alias
    def player_binary(self) -> str | None:
        return self.player_backend()

    def is_ready(self) -> bool:
        return (
            self.config.tts_enabled
            and self.config.piper_voice_model.exists()
            and self.player_backend() is not None
        )

    def _load_voice(self):
        if self._voice is None:
            from piper_tts import PiperVoice

            self._voice = PiperVoice.load(str(self.config.piper_voice_model))
        return self._voice

    def _play_wav(self, wav_path: Path) -> None:
        backend = self.player_backend()
        if backend == "winsound":
            import winsound  # type: ignore[import-not-found]

            winsound.PlaySound(str(wav_path), winsound.SND_FILENAME)
            return
        if backend in {"afplay", "paplay", "aplay"}:
            subprocess.run(
                [backend, str(wav_path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            return
        if backend == "sounddevice":
            _play_wav_sounddevice(wav_path)

    def speak(self, text: str) -> bool:
        """Speak text aloud if Piper voice model is installed; returns True if spoken."""
        if not self.is_ready():
            return False

        spoken_text = _clean_for_speech(text)
        if not spoken_text:
            return False

        voice = self._load_voice()
        with tempfile.TemporaryDirectory(prefix="kroos_tts_") as tmpdir:
            wav_path = Path(tmpdir) / "reply.wav"
            with wave.open(str(wav_path), "wb") as wav_file:
                voice.synthesize_wav(spoken_text, wav_file)
            self._play_wav(wav_path)
        return True
