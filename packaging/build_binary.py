"""Build standalone single-file executable (kroos.exe / kroos) via PyInstaller."""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    if not shutil.which("pyinstaller") and subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--version"],
        capture_output=True,
        check=False,
    ).returncode != 0:
        print(
            "PyInstaller belum terpasang.\n"
            "Jalankan dulu: .venv/bin/pip install pyinstaller  (Windows: .venv\\Scripts\\pip install pyinstaller)"
        )
        return 1

    sys_tag = platform.system().lower()
    binary_name = "kroos" if sys_tag == "windows" else f"kroos-{sys_tag}"
    sep = ";" if sys_tag == "windows" else ":"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--console",
        "--name",
        binary_name,
        "--paths",
        str(ROOT / "src"),
        "--add-data",
        f"{ROOT / 'assets'}{sep}assets",
        "--hidden-import",
        "piper_tts",
        "--hidden-import",
        "faster_whisper",
        "--hidden-import",
        "sounddevice",
        str(ROOT / "src" / "kroos" / "cli.py"),
    ]

    print("Membangun executable standalone:", " ".join(cmd))
    res = subprocess.run(cmd, cwd=str(ROOT), check=False)
    if res.returncode == 0:
        ext = ".exe" if sys_tag == "windows" else ""
        print(f"\nSelesai! Binary siap di: {ROOT / 'dist' / (binary_name + ext)}")
        print("Pastikan file .env dan folder models/ diletakkan di folder yang sama dengan binary tersebut.")
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
