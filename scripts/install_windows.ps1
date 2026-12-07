# Installer 1-klik untuk Windows 10/11 (PowerShell)
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $RootDir

Write-Host "=== Kroos by elhalc8n - Windows Setup ===" -ForegroundColor Cyan

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools
.\.venv\Scripts\pip.exe install -e .

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
}

if (-not (Test-Path "models")) {
    New-Item -ItemType Directory -Path "models" | Out-Null
}

if (-not (Test-Path "models\id_ID-news_tts-medium.onnx")) {
    Write-Host "Mengunduh model suara Bahasa Indonesia (Piper TTS)..." -ForegroundColor Yellow
    .\.venv\Scripts\python.exe -m piper_tts.download_voices id_ID-news_tts-medium --download-dir models
}

.\.venv\Scripts\kroos.exe install-shortcut --mode voice

Write-Host ""
Write-Host "Selesai! Shortcut 'Kroos (elhalc8n)' sudah dibuat di Desktop & Start Menu." -ForegroundColor Green
Write-Host "Pastikan Ollama sudah terpasang (https://ollama.com/download/windows) lalu jalankan:"
Write-Host "  ollama pull qwen2.5:3b"
Write-Host "Setelah itu tinggal klik ganda shortcut 'Kroos (elhalc8n)' di Desktop!"
