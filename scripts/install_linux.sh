#!/usr/bin/env bash
set -euo pipefail

# Installer 1-klik untuk Linux (Pop!_OS COSMIC, Ubuntu, Debian, Fedora, Arch)
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "=== Kroos by elhalc8n — Linux Setup ==="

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
echo "Selesai! Jika Ollama belum terpasang, jalankan:"
echo "  curl -fsSL https://ollama.com/install.sh | sh && ollama pull qwen2.5:3b"
echo "Lalu buka 'Kroos (elhalc8n)' dari App Launcher atau ketik 'kroos voice' di terminal!"
