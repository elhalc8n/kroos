#!/usr/bin/env bash
set -euo pipefail

# Installer 1-klik untuk macOS (Apple Silicon & Intel)
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "=== Kroos by elhalc8n — macOS Setup ==="

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

.venv/bin/pip install --upgrade pip setuptools
.venv/bin/pip install -e .

if [ ! -f ".env" ]; then
  cp .env.example .env
fi

mkdir -p models
if [ ! -f "models/id_ID-news_tts-medium.onnx" ]; then
  echo "Mengunduh model suara Bahasa Indonesia (Piper TTS)..."
  .venv/bin/python -m piper_tts.download_voices id_ID-news_tts-medium --download-dir models
fi

.venv/bin/kroos install-shortcut --mode voice

echo ""
echo "Selesai! Aplikasi 'Kroos.app' sudah dibuat di ~/Applications (bisa dibuka lewat Spotlight)."
echo "Pastikan Ollama terpasang (brew install ollama / https://ollama.com/download/mac) lalu jalankan:"
echo "  ollama pull qwen2.5:3b"
