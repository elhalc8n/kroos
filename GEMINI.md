# Project Guide — `elhalc8n-kroos`

## Identitas & Filosofi
- **Brand:** `elhalc8n` (Federico Valverde #8 — *El Halcón*, kecepatan dan eksekusi).
- **Asisten:** **Kroos** (Toni Kroos #8 — ketenangan, akurasi tinggi, pengatur tempo) dengan rencana modul **Scholes Vision** di Fase 2 (Paul Scholes — visi menyeluruh terhadap layar).
- **Target Lingkungan:** Linux Pop!_OS **Wayland (COSMIC Desktop)**, PipeWire (`pw-record`, `paplay`, `pactl`), CPU 4-core / 15 GB RAM / NVIDIA 940MX 2 GB VRAM.

## Arsitektur & Konvensi
- **100% Lokal (Offline-First):**
  - Otak: **Ollama** (`/api/chat` native tool-calling), default `qwen2.5:3b` agar ringan di CPU/RAM namun tetap presisi berbahasa Indonesia.
  - Telinga (STT): **Faster-Whisper** (`int8` di CPU) + PipeWire `pw-record`.
  - Suara (TTS): **Piper TTS** (`piper_tts`, model Indonesia `id_ID-news_tts-medium.onnx`) + `paplay`.
  - Tangan (Fase 1): `.desktop` app launcher (`gtk-launch`), `xdg-open`, `pactl`, Git status monitor untuk `~/Projects`.
  - Mata & Kursor (Fase 2 — `src/kroos/vision/`): screenshot Wayland + `ydotool` (`/dev/uinput`) — jangan gunakan `xdotool`/`pyautogui` sebagai metode utama karena sesi berjalan di Wayland.
- **Keamanan:** Semua eksekusi proses wajib `shell=False` dengan argumen eksplisit. Setiap aksi destruktif atau kontrol kursor otomatis di Fase 2 wajib memiliki kill-switch dan konfirmasi pengguna.

## Perintah Penting
- Environment: selalu gunakan `.venv/bin/python`, `.venv/bin/pip`, `.venv/bin/pytest`, `.venv/bin/kroos`.
- Setelah menambah dependensi Python: `.venv/bin/pip freeze > requirements.txt`.
- Verifikasi cepat: `.venv/bin/pytest` dan `.venv/bin/kroos doctor`.
