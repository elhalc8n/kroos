"""Local HTTP bridge connecting the Tauri v2 Radial HUD to Kroos Python engine."""

from __future__ import annotations

import json
import os
import platform
import shutil
import signal
import subprocess
import tempfile
import threading
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import numpy as np

from kroos import __version__
from kroos.brain import KroosBrain
from kroos.config import PROJECT_ROOT, KroosConfig
from kroos.ears import KroosEars
from kroos.tools import build_default_registry
from kroos.tools.apps import list_installed_apps, open_application
from kroos.tools.projects import list_projects_status
from kroos.tools.system import get_system_status
from kroos.voice import KroosVoice


CURRENT_OS = platform.system().lower()


class LiveRecorder:
    """Non-blocking start/stop microphone recorder for GUI Push-to-Talk."""

    def __init__(self, ears: KroosEars) -> None:
        self.ears = ears
        self._lock = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._sd_stream = None
        self._sd_chunks: list[np.ndarray] = []
        self._wav_path: Path | None = None
        self._recording = False

    @property
    def is_recording(self) -> bool:
        return self._recording

    def start(self) -> dict[str, Any]:
        with self._lock:
            if self._recording:
                return {"ok": True, "recording": True}

            backend = self.ears.recorder_backend()
            if backend is None:
                return {"ok": False, "error": "Backend perekam mikrofon tidak tersedia."}

            fd, raw_path = tempfile.mkstemp(prefix="kroos_gui_rec_", suffix=".wav")
            os.close(fd)
            wav_path = Path(raw_path)
            wav_path.unlink(missing_ok=True)
            self._wav_path = wav_path

            if backend == "sounddevice":
                import sounddevice as sd

                self._sd_chunks = []

                def callback(indata, _frames, _time_info, _status) -> None:
                    self._sd_chunks.append(indata.copy())

                self._sd_stream = sd.InputStream(
                    samplerate=16000, channels=1, dtype="int16", callback=callback
                )
                self._sd_stream.start()
            elif backend == "pw-record":
                self._proc = subprocess.Popen(
                    ["pw-record", "--rate", "16000", "--channels", "1", "--format", "s16", str(wav_path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                self._proc = subprocess.Popen(
                    ["arecord", "-f", "S16_LE", "-r", "16000", "-c", "1", "-t", "wav", str(wav_path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )

            self._recording = True
            return {"ok": True, "recording": True, "backend": backend}

    def stop_and_get_wav(self) -> Path | None:
        with self._lock:
            if not self._recording:
                return None
            self._recording = False
            wav_path = self._wav_path
            self._wav_path = None

            if self._sd_stream is not None:
                try:
                    self._sd_stream.stop()
                    self._sd_stream.close()
                finally:
                    self._sd_stream = None
                if self._sd_chunks and wav_path is not None:
                    audio = np.concatenate(self._sd_chunks, axis=0)
                    with wave.open(str(wav_path), "wb") as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(16000)
                        wf.writeframes(audio.tobytes())
                self._sd_chunks = []

            if self._proc is not None:
                proc = self._proc
                self._proc = None
                if proc.poll() is None:
                    proc.send_signal(signal.SIGINT)
                    try:
                        proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        proc.terminate()
                        proc.wait(timeout=2)

            if wav_path and wav_path.exists() and wav_path.stat().st_size >= 1024:
                return wav_path
            if wav_path:
                wav_path.unlink(missing_ok=True)
            return None


def launch_native_terminal_chat() -> dict[str, Any]:
    """Open the OS native terminal running `kroos chat`."""
    bin_dir = Path(os.sys.executable).resolve().parent
    kroos_bin = bin_dir / ("kroos.exe" if CURRENT_OS == "windows" else "kroos")
    cmd_str = f'"{kroos_bin}" chat' if kroos_bin.exists() else f'"{os.sys.executable}" -m kroos.cli chat'

    if CURRENT_OS == "windows":
        if shutil.which("wt"):
            subprocess.Popen(["wt", "-d", str(PROJECT_ROOT), "cmd", "/k", cmd_str])
            return {"ok": True, "terminal": "Windows Terminal"}
        subprocess.Popen(["cmd", "/c", "start", "cmd", "/k", f'cd /d "{PROJECT_ROOT}" && {cmd_str}'])
        return {"ok": True, "terminal": "cmd"}

    if CURRENT_OS == "darwin":
        script = f'tell application "Terminal" to do script "cd \\"{PROJECT_ROOT}\\" && {cmd_str}"'
        subprocess.Popen(["osascript", "-e", script])
        subprocess.Popen(["osascript", "-e", 'tell application "Terminal" to activate'])
        return {"ok": True, "terminal": "Terminal.app"}

    # Linux terminals (COSMIC first!)
    linux_terms = [
        ("cosmic-term", ["cosmic-term", "--", "bash", "-lc", f'cd "{PROJECT_ROOT}" && {cmd_str}; exec bash']),
        ("gnome-terminal", ["gnome-terminal", "--", "bash", "-lc", f'cd "{PROJECT_ROOT}" && {cmd_str}; exec bash']),
        ("konsole", ["konsole", "-e", "bash", "-lc", f'cd "{PROJECT_ROOT}" && {cmd_str}; exec bash']),
        ("alacritty", ["alacritty", "-e", "bash", "-lc", f'cd "{PROJECT_ROOT}" && {cmd_str}; exec bash']),
        ("kitty", ["kitty", "bash", "-lc", f'cd "{PROJECT_ROOT}" && {cmd_str}; exec bash']),
        ("x-terminal-emulator", ["x-terminal-emulator", "-e", f'bash -lc \'cd "{PROJECT_ROOT}" && {cmd_str}; exec bash\'']),
    ]
    for name, argv in linux_terms:
        if shutil.which(name):
            subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return {"ok": True, "terminal": name}

    return {"ok": False, "error": "Terminal Linux tidak ditemukan di PATH."}


def _update_env_file(updates: dict[str, str]) -> None:
    env_path = PROJECT_ROOT / ".env"
    lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    applied: set[str] = set()
    new_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in updates:
                new_lines.append(f"{key}={updates[key]}")
                applied.add(key)
                continue
        new_lines.append(line)
    for key, val in updates.items():
        if key not in applied:
            new_lines.append(f"{key}={val}")
    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


class KroosRuntime:
    """Shared stateful engine instance for the local HTTP server."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.reload()

    def reload(self) -> None:
        self.config = KroosConfig.load()
        self.registry = build_default_registry(self.config)
        self.brain = KroosBrain(self.config, self.registry)
        self.ears = KroosEars(self.config)
        self.voice = KroosVoice(self.config)
        self.recorder = LiveRecorder(self.ears)

    def health_payload(self) -> dict[str, Any]:
        ollama = self.brain.health_check()
        return {
            "ok": True,
            "version": __version__,
            "assistant_name": self.config.assistant_name,
            "user_name": self.config.user_name,
            "os": platform.system(),
            "ollama": ollama,
            "whisper_model": self.config.whisper_model,
            "tts_enabled": self.config.tts_enabled,
            "tts_ready": self.voice.is_ready(),
            "recorder_backend": self.ears.recorder_backend(),
            "player_backend": self.voice.player_backend(),
            "recording": self.recorder.is_recording,
            "system": get_system_status(),
        }


def make_handler(runtime: KroosRuntime):
    class KroosAPIHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return  # Keep terminal output clean

        def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            try:
                return json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                return {}

        def do_OPTIONS(self) -> None:
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path == "/api/health":
                self._send_json(runtime.health_payload())
                return
            if path == "/api/projects":
                self._send_json(list_projects_status(runtime.config.projects_dir))
                return
            if path == "/api/apps":
                self._send_json(list_installed_apps(limit=30))
                return
            if path == "/api/settings":
                cfg = runtime.config
                self._send_json(
                    {
                        "ok": True,
                        "settings": {
                            "ASSISTANT_NAME": cfg.assistant_name,
                            "USER_NAME": cfg.user_name,
                            "OLLAMA_MODEL": cfg.ollama_model,
                            "WHISPER_MODEL": cfg.whisper_model,
                            "TTS_ENABLED": cfg.tts_enabled,
                            "PROJECTS_DIR": str(cfg.projects_dir),
                        },
                        "available_models": runtime.brain.health_check().get("models", []),
                    }
                )
                return
            self._send_json({"ok": False, "error": f"Endpoint tidak ditemukan: {path}"}, status=404)

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]
            body = self._read_json()

            if path == "/api/chat":
                msg = str(body.get("message", "")).strip()
                speak = bool(body.get("speak", False))
                if not msg:
                    self._send_json({"ok": False, "error": "Pesan kosong."}, status=400)
                    return
                try:
                    with runtime.lock:
                        reply = runtime.brain.chat(msg)
                    if speak and reply.text:
                        threading.Thread(target=runtime.voice.speak, args=(reply.text,), daemon=True).start()
                    self._send_json(
                        {
                            "ok": True,
                            "reply": reply.text,
                            "tool_events": [
                                {"name": e.name, "arguments": e.arguments, "result": e.result}
                                for e in reply.tool_events
                            ],
                        }
                    )
                except Exception as exc:
                    self._send_json({"ok": False, "error": str(exc)}, status=500)
                return

            if path == "/api/reset":
                with runtime.lock:
                    runtime.brain.reset_history()
                self._send_json({"ok": True})
                return

            if path == "/api/voice/start":
                self._send_json(runtime.recorder.start())
                return

            if path == "/api/voice/stop":
                wav_path = runtime.recorder.stop_and_get_wav()
                if wav_path is None:
                    self._send_json({"ok": False, "error": "Suara tidak terdeteksi, coba bicara lebih dekat."})
                    return
                try:
                    transcript = runtime.ears.transcribe_file(wav_path)
                finally:
                    wav_path.unlink(missing_ok=True)
                if not transcript:
                    self._send_json({"ok": False, "error": "Transkripsi kosong, coba ulangi."})
                    return
                try:
                    with runtime.lock:
                        reply = runtime.brain.chat(transcript)
                    spoken = False
                    if reply.text and runtime.voice.is_ready():
                        spoken = True
                        threading.Thread(target=runtime.voice.speak, args=(reply.text,), daemon=True).start()
                    self._send_json(
                        {
                            "ok": True,
                            "transcript": transcript,
                            "reply": reply.text,
                            "spoken": spoken,
                            "tool_events": [
                                {"name": e.name, "arguments": e.arguments, "result": e.result}
                                for e in reply.tool_events
                            ],
                        }
                    )
                except Exception as exc:
                    self._send_json({"ok": False, "transcript": transcript, "error": str(exc)}, status=500)
                return

            if path == "/api/apps/open":
                app_name = str(body.get("app_name", "")).strip()
                self._send_json(open_application(app_name))
                return

            if path == "/api/terminal/open":
                self._send_json(launch_native_terminal_chat())
                return

            if path == "/api/settings":
                allowed = {"USER_NAME", "OLLAMA_MODEL", "WHISPER_MODEL", "TTS_ENABLED", "PROJECTS_DIR"}
                updates: dict[str, str] = {}
                for k, v in body.items():
                    if k in allowed:
                        updates[k] = "true" if v is True else ("false" if v is False else str(v).strip())
                if updates:
                    _update_env_file(updates)
                    with runtime.lock:
                        runtime.reload()
                self._send_json({"ok": True, "updated": updates})
                return

            self._send_json({"ok": False, "error": f"Endpoint tidak ditemukan: {path}"}, status=404)

    return KroosAPIHandler


def serve_forever(host: str = "127.0.0.1", port: int = 8765) -> int:
    runtime = KroosRuntime()
    server = ThreadingHTTPServer((host, port), make_handler(runtime))
    print(f"Kroos local API server aktif di http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
