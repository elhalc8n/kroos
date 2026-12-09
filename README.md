<p align="center">
  <img src="assets/logo.png" width="120" alt="falc8n logo" />
</p>

<h1 align="center"><code>elhalc8n/kroos</code> — Kroos Desktop AI</h1>

<p align="center">
  <strong>Asisten Desktop AI 100% Lokal &amp; Lintas Platform (Linux, Windows, macOS)</strong><br/>
  <em>Tanpa API Key · Privasi Penuh · Suara Bahasa Indonesia · Kontrol Aplikasi &amp; Proyek</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/OS-Linux%20%7C%20Windows%20%7C%20macOS-0EA5E9?style=flat-square" alt="Cross Platform" />
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/Mode-100%25%20Offline-10B981?style=flat-square" alt="100% Offline" />
  <img src="https://img.shields.io/badge/Brand-falc8n%20%2F%20elhalc8n-F59E0B?style=flat-square" alt="elhalc8n" />
</p>

---

## Filosofi `falc8n` / `elhalc8n`

Identitas sistem ini terinspirasi dari tiga gelandang maestro lini tengah:
- **`elhalc8n` (*Federico Valverde #8 — El Halcón*)**: energi, kecepatan, dan eksekusi *box-to-box* tanpa lelah. Logo **`falc8n`** memadukan siluet arsitektur **Santiago Bernabéu** dalam bentuk angka **`8`** terputus yang membentuk kepala & ekor elang.
- **Kroos (*Toni Kroos #8*)**: otak pengatur tempo yang tenang, akurat, dan presisi dalam memilih serta menjalankan tools desktop.
- **Scholes Vision *(Fase 2 — Paul Scholes)***: visi membaca seluruh layar sebelum menggerakkan kursor & melakukan interaksi otomatis.

---

## Fitur Utama

| Modul | Teknologi Lokal | Dukungan OS |
|---|---|---|
| **Otak (LLM + Tool Calling)** | **Ollama** (`qwen2.5:3b` / `qwen2.5:1.5b`) | Linux · Windows · macOS |
| **Telinga (Speech-to-Text)** | **Faster-Whisper** (`int8` CPU) + `sounddevice` / PipeWire | Linux · Windows · macOS |
| **Suara (Text-to-Speech)** | **Piper TTS** (`id_ID-news_tts-medium`) + `winsound` / `afplay` / `paplay` | Linux · Windows · macOS |
| **App & URL Launcher** | `.desktop` (`gtk-launch`), Windows Start Menu (`.lnk` / `startfile`), macOS `.app` (`open -a`) | Linux · Windows · macOS |
| **Kontrol Sistem & Volume** | `psutil` + `pactl` (Linux) / PowerShell (Windows) / `osascript` (macOS) | Linux · Windows · macOS |
| **Monitor Proyek Git** | Pemantauan status branch, file belum di-commit & commit terakhir di `PROJECTS_DIR` | Linux · Windows · macOS |
| **Shortcut & Binary Mandiri** | `kroos install-shortcut` + builder PyInstaller (`.exe` / binary Linux & macOS) | Linux · Windows · macOS |

---

## Persyaratan Umum

1. **Python 3.11+** ([python.org](https://www.python.org/downloads/))
2. **Ollama** ([ollama.com/download](https://ollama.com/download)) + model lokal:
   ```bash
   ollama pull qwen2.5:3b
   ```
   *(Jika RAM < 8 GB atau ingin respons ekstra cepat di CPU, gunakan `ollama pull qwen2.5:1.5b` dan ubah `OLLAMA_MODEL=qwen2.5:1.5b` di `.env`.)*
3. **Mikrofon & Speaker** (untuk mode suara `kroos voice`).

---

## Panduan Instalasi per Sistem Operasi

### Linux (Pop!_OS COSMIC, Ubuntu, Debian, Fedora, Arch)

```bash
git clone <url-repo-anda> elhalc8n-kroos
cd elhalc8n-kroos
chmod +x scripts/install_linux.sh
./scripts/install_linux.sh
```

Script di atas otomatis:
- Membuat `.venv` dan memasang semua dependensi.
- Mengunduh model suara Bahasa Indonesia Piper (`id_ID-news_tts-medium`).
- Memasang perintah global **`kroos`** di `~/.local/bin/kroos`.
- Membuat shortcut aplikasi **`Kroos (elhalc8n)`** dengan logo `falc8n` di App Launcher (`~/.local/share/applications/elhalc8n-kroos.desktop`).

*(Pastikan `~/.local/bin` ada di `PATH` Anda; dan untuk Linux, `pipewire-utils`/`alsa-utils` sudah umum terpasang bawaan.)*

---

### Windows 10 / 11 (PowerShell)

1. Pasang **Python 3.11+** (centang *"Add Python to PATH"*) dan **Ollama for Windows** dari [ollama.com/download/windows](https://ollama.com/download/windows), lalu jalankan `ollama pull qwen2.5:3b`.
2. Buka PowerShell di folder proyek lalu jalankan:
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\scripts\install_windows.ps1
   ```
3. Script otomatis membuat `.venv`, mengunduh suara Indonesia, membuat **`Kroos.bat`**, serta memasang shortcut **`Kroos (elhalc8n)`** langsung di **Desktop** dan **Start Menu**!

---

### macOS (Apple Silicon & Intel)

1. Pasang **Ollama** (`brew install ollama` atau dari [ollama.com/download/mac](https://ollama.com/download/mac)) lalu jalankan `ollama pull qwen2.5:3b`.
2. Jalankan installer:
   ```bash
   chmod +x scripts/install_macos.sh
   ./scripts/install_macos.sh
   ```
3. Script otomatis membuat bundle aplikasi **`~/Applications/Kroos.app`** (bisa langsung dibuka dari **Spotlight** / **Launchpad**) dan symlink CLI `~/.local/bin/kroos`.
4. *(Saat pertama kali memakai mode suara, izinkan akses **Microphone** untuk Terminal di System Settings -> Privacy & Security.)*

---

## Cara Penggunaan

```bash
# Cek kesiapan semua komponen (Ollama, model, mic, speaker, Piper TTS)
kroos doctor

# Jalankan mode teks interaktif
kroos chat

# Jalankan mode suara (Push-to-Talk + balasan suara Bahasa Indonesia)
kroos voice

# Pasang ulang shortcut desktop & CLI (mode default: voice atau chat)
kroos install-shortcut --mode voice

# Lihat daftar tool desktop yang terdaftar
kroos tools

# Tes satu tool langsung tanpa LLM
kroos exec get_system_status
kroos exec check_projects
kroos exec open_application '{"app_name": "chrome"}'
```

Perintah di dalam sesi `chat` / `voice`:
- `/voice` — pindah ke mode suara (*Push-to-Talk*)
- `/text` — pindah ke mode teks
- `/reset` — bersihkan riwayat percakapan
- `/exit` — keluar dari Kroos

---

## Mode Aplikasi Desktop (Tauri v2 Glassy Radial HUD)

Selain CLI, `elhalc8n/kroos` dilengkapi aplikasi desktop **Tauri v2** bergaya *Glassy Radial HUD* (1 Core Orb logo `falc8n` di tengah + 4 tombol melingkar: **Voice**, **Text/CLI**, **Projects & Apps**, **Settings**):

### Prasyarat Linux (sekali saja)
```bash
sudo apt update && sudo apt install -y libwebkit2gtk-4.1-dev libgtk-3-dev librsvg2-dev libayatana-appindicator3-dev libssl-dev
```

### Jalankan & Build Installer Native (`.AppImage`/`.deb`, `.msi`/`.exe`, `.dmg`/`.app`)
```bash
cd desktop
npm install

# Jalankan mode pengembangan (otomatis menghidupkan backend `kroos serve`)
npm run tauri:dev

# Build installer native untuk OS aktif
npm run tauri:build
```

---

## Membangun File Executable Mandiri (`.exe` / Binary)

Ingin mendistribusikan **Kroos** sebagai file executable mandiri (`kroos.exe` di Windows, `kroos-linux` di Linux, atau `kroos-darwin` di macOS) tanpa mengharuskan pengguna menginstal Python?

### Build Lokal (di OS target)
```bash
# Pasang PyInstaller di .venv
.venv/bin/pip install pyinstaller          # Linux / macOS
# .\.venv\Scripts\pip.exe install pyinstaller  # Windows

# Build binary standalone ke folder dist/
.venv/bin/python packaging/build_binary.py
```
Letakkan file `.env` dan folder `models/` di sebelah file executable hasil build di `dist/`.

### Build Otomatis Semua OS via GitHub Actions
Repo ini sudah menyertakan workflow [`.github/workflows/release.yml`](.github/workflows/release.yml). Cukup push tag versi (misalnya `git tag v0.2.0 && git push origin v0.2.0`) dan GitHub Actions akan otomatis menguji serta membangun binary untuk **Windows (`.exe`)**, **Linux**, dan **macOS** sekaligus!

---

## Struktur Proyek

```text
elhalc8n-kroos/
├── .github/workflows/release.yml   # CI build otomatis .exe (Windows), Linux & macOS
├── assets/falc8n-logo.svg          # Logo vektor falc8n (siluet Bernabéu + angka 8 elang)
├── packaging/build_binary.py       # Script PyInstaller untuk build executable mandiri
├── scripts/
│   ├── install_linux.sh            # Installer 1-klik Linux + .desktop shortcut
│   ├── install_windows.ps1         # Installer 1-klik Windows + Desktop/Start Menu shortcut
│   └── install_macos.sh            # Installer 1-klik macOS + Kroos.app bundle
├── src/kroos/
│   ├── config.py                   # Konfigurasi .env (mendukung mode source & PyInstaller)
│   ├── cli.py                      # CLI interaktif (chat, voice, doctor, tools, install-shortcut)
│   ├── shortcuts.py                # Generator shortcut & launcher native per OS
│   ├── brain/                      # Ollama /api/chat client & tool-calling loop
│   ├── ears/                       # Perekam lintas OS (sounddevice / PipeWire) + Faster-Whisper
│   ├── voice/                      # Piper TTS + playback (winsound / afplay / paplay)
│   ├── tools/                      # App launcher, sistem/volume, dan monitor Git proyek
│   └── vision/                     # Placeholder Fase 2 (Scholes Vision & kontrol kursor)
└── tests/                          # Unit tests lintas OS (pytest)
```

---

## Roadmap

- [x] **Fase 1 (v0.2.0):** Dukungan penuh **Linux, Windows, dan macOS**, 100% lokal (Ollama + Faster-Whisper + Piper TTS), shortcut desktop native, installer per OS, serta pipeline build `.exe`/binary mandiri.
- [ ] **Fase 2 — Scholes Vision & Kontrol Kursor:** Screenshot lintas OS + AI Vision + kontrol kursor/keyboard otomatis (`ydotool` di Linux Wayland, native input di Windows/macOS) lengkap dengan *kill-switch* & konfirmasi keamanan.
- [ ] **Fase 3 — Always-On Wake Word & Tray App:** Panggilan hands-free *"Kroos"* + ikon system tray berlogo **`falc8n`**.
# kroos
