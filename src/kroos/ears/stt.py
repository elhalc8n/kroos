"""Cross-platform local speech-to-text (sounddevice / PipeWire + Faster-Whisper CPU int8)."""

from __future__ import annotations

import os
import platform
import shutil
import signal
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

from kroos.config import KroosConfig


CURRENT_OS = platform.system().lower()


def _sounddevice_available() -> bool:
    try:
        import sounddevice  # noqa: F401

        return True
    except Exception:
        return False


class KroosEars:
    """Cross-platform push-to-talk audio recorder and Faster-Whisper transcriber."""

    def __init__(self, config: KroosConfig) -> None:
        self.config = config
        self._model = None

    def recorder_backend(self) -> str | None:
        if CURRENT_OS == "linux":
            for candidate in ("pw-record", "arecord"):
                if shutil.which(candidate):
                    return candidate
        if _sounddevice_available():
            return "sounddevice"
        for candidate in ("pw-record", "arecord"):
            if shutil.which(candidate):
                return candidate
        return None

    # Backward-compatible alias
    def recorder_binary(self) -> str | None:
        return self.recorder_backend()

    def _load_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(
                self.config.whisper_model,
                device=self.config.whisper_device,
                compute_type=self.config.whisper_compute_type,
            )
        return self._model

    def _record_via_sounddevice(self, output_wav: Path, sample_rate: int = 16000) -> Path:
        import sounddevice as sd

        chunks: list[np.ndarray] = []

        def callback(indata, _frames, _time_info, _status) -> None:
            chunks.append(indata.copy())

        with sd.InputStream(samplerate=sample_rate, channels=1, dtype="int16", callback=callback):
            input("Merekam... bicara sekarang, lalu tekan ENTER untuk berhenti: ")

        if not chunks:
            return output_wav

        audio = np.concatenate(chunks, axis=0)
        with wave.open(str(output_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(audio.tobytes())
        return output_wav

    def record_push_to_talk(self, output_wav: Path) -> Path:
        """Record 16kHz mono WAV until the user presses Enter."""
        backend = self.recorder_backend()
        if backend is None:
            raise RuntimeError(
                "Tidak ditemukan backend perekam mikrofon (sounddevice / pw-record / arecord)."
            )

        if backend == "sounddevice":
            return self._record_via_sounddevice(output_wav)

        if backend == "pw-record":
            cmd = [
                "pw-record",
                "--rate",
                "16000",
                "--channels",
                "1",
                "--format",
                "s16",
                str(output_wav),
            ]
        else:
            cmd = [
                "arecord",
                "-f",
                "S16_LE",
                "-r",
                "16000",
                "-c",
                "1",
                "-t",
                "wav",
                str(output_wav),
            ]

        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            input("Merekam... bicara sekarang, lalu tekan ENTER untuk berhenti: ")
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=2)

        return output_wav

    def transcribe_file(self, audio_path: Path) -> str:
        """Transcribe an audio file locally with Faster-Whisper."""
        model = self._load_model()
        segments, _info = model.transcribe(
            str(audio_path),
            language=self.config.whisper_language or None,
            vad_filter=True,
            beam_size=5,
        )
        return " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()

    def record_once_to_temp(self) -> Path | None:
        """Record one push-to-talk utterance into a temporary WAV file and return its path."""
        fd, raw_path = tempfile.mkstemp(prefix="kroos_rec_", suffix=".wav")
        os.close(fd)
        wav_path = Path(raw_path)
        wav_path.unlink(missing_ok=True)
        self.record_push_to_talk(wav_path)
        if not wav_path.exists() or wav_path.stat().st_size < 1024:
            wav_path.unlink(missing_ok=True)
            return None
        return wav_path

    def listen_once(self) -> str:
        """Record one push-to-talk utterance and transcribe it."""
        wav_path = self.record_once_to_temp()
        if wav_path is None:
            return ""
        try:
            return self.transcribe_file(wav_path)
        finally:
            wav_path.unlink(missing_ok=True)
