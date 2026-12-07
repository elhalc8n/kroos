"""Typed cross-platform configuration loader for Kroos by elhalc8n."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def resolve_app_root() -> Path:
    """Resolve project root for both source runs and frozen PyInstaller binaries."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


PROJECT_ROOT = resolve_app_root()


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class KroosConfig:
    assistant_name: str
    user_name: str
    ollama_base_url: str
    ollama_model: str
    ollama_timeout_sec: float
    whisper_model: str
    whisper_device: str
    whisper_compute_type: str
    whisper_language: str
    audio_max_seconds: int
    piper_voice_model: Path
    tts_enabled: bool
    projects_dir: Path

    @classmethod
    def load(cls, env_path: Path | None = None) -> "KroosConfig":
        target_env = env_path or (PROJECT_ROOT / ".env")
        if target_env.exists():
            load_dotenv(dotenv_path=target_env, override=True)

        voice_raw = os.getenv("PIPER_VOICE_MODEL", "models/id_ID-news_tts-medium.onnx").strip()
        voice_path = Path(voice_raw)
        if not voice_path.is_absolute():
            voice_path = (PROJECT_ROOT / voice_path).resolve()

        default_projects = Path.home() / "Projects"
        projects_raw = os.getenv("PROJECTS_DIR", "").strip()
        projects_path = Path(projects_raw).expanduser().resolve() if projects_raw else default_projects

        return cls(
            assistant_name=os.getenv("ASSISTANT_NAME", "Kroos").strip(),
            user_name=os.getenv("USER_NAME", "Peno").strip(),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:3b").strip(),
            ollama_timeout_sec=float(os.getenv("OLLAMA_TIMEOUT_SEC", "120")),
            whisper_model=os.getenv("WHISPER_MODEL", "small").strip(),
            whisper_device=os.getenv("WHISPER_DEVICE", "cpu").strip(),
            whisper_compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8").strip(),
            whisper_language=os.getenv("WHISPER_LANGUAGE", "id").strip(),
            audio_max_seconds=int(os.getenv("AUDIO_MAX_SECONDS", "15")),
            piper_voice_model=voice_path,
            tts_enabled=_parse_bool(os.getenv("TTS_ENABLED"), default=True),
            projects_dir=projects_path,
        )
