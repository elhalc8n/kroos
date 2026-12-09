"""Cross-platform desktop shortcut & CLI launcher installer (Linux, Windows, macOS)."""

from __future__ import annotations

import os
import platform
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

from kroos.config import PROJECT_ROOT


def _resolve_kroos_executable() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve()
    bin_dir = Path(sys.executable).resolve().parent
    for name in ("kroos.exe", "kroos"):
        candidate = bin_dir / name
        if candidate.exists():
            return candidate
    return Path(sys.executable).resolve()


def _install_linux_shortcut(mode: str = "voice") -> dict[str, Any]:
    exe = _resolve_kroos_executable()
    icon_path = PROJECT_ROOT / "assets" / "logo.png"
    if not icon_path.exists():
        icon_path = PROJECT_ROOT / "assets" / "falc8n-logo.svg"

    # 1. Symlink into ~/.local/bin/kroos so `kroos` works globally in terminal
    local_bin = Path.home() / ".local" / "bin"
    local_bin.mkdir(parents=True, exist_ok=True)
    bin_link = local_bin / "kroos"
    if not (bin_link.is_symlink() and bin_link.resolve() == exe):
        if bin_link.is_symlink() or bin_link.exists():
            bin_link.unlink()
        bin_link.symlink_to(exe)

    # 2. Desktop entry in ~/.local/share/applications/elhalc8n-kroos.desktop
    apps_dir = Path.home() / ".local" / "share" / "applications"
    apps_dir.mkdir(parents=True, exist_ok=True)
    desktop_file = apps_dir / "elhalc8n-kroos.desktop"
    exec_cmd = f'"{exe}" {mode}' if exe.name.startswith("kroos") else f'"{exe}" -m kroos.cli {mode}'

    content = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Version=1.0\n"
        "Name=Kroos (elhalc8n)\n"
        "GenericName=Local AI Desktop Assistant\n"
        "Comment=Kroos by elhalc8n — 100% local voice & desktop AI assistant\n"
        f"Path={PROJECT_ROOT}\n"
        f"Exec={exec_cmd}\n"
        f"Icon={icon_path}\n"
        "Terminal=true\n"
        "Categories=Utility;Development;\n"
        "Keywords=AI;Voice;Assistant;Kroos;elhalc8n;\n"
    )
    desktop_file.write_text(content, encoding="utf-8")
    desktop_file.chmod(desktop_file.stat().st_mode | stat.S_IXUSR)

    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(apps_dir)], capture_output=True, check=False)

    return {
        "ok": True,
        "os": "Linux",
        "cli_command": str(bin_link),
        "desktop_shortcut": str(desktop_file),
        "icon": str(icon_path),
        "mode": mode,
    }


def _install_macos_shortcut(mode: str = "voice") -> dict[str, Any]:
    exe = _resolve_kroos_executable()
    local_bin = Path.home() / ".local" / "bin"
    local_bin.mkdir(parents=True, exist_ok=True)
    bin_link = local_bin / "kroos"
    if not (bin_link.is_symlink() and bin_link.resolve() == exe):
        if bin_link.is_symlink() or bin_link.exists():
            bin_link.unlink()
        bin_link.symlink_to(exe)

    app_bundle = Path.home() / "Applications" / "Kroos.app"
    macos_dir = app_bundle / "Contents" / "MacOS"
    macos_dir.mkdir(parents=True, exist_ok=True)

    plist = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0"><dict>\n'
        "  <key>CFBundleName</key><string>Kroos</string>\n"
        "  <key>CFBundleDisplayName</key><string>Kroos (elhalc8n)</string>\n"
        "  <key>CFBundleIdentifier</key><string>id.elhalc8n.kroos</string>\n"
        "  <key>CFBundleVersion</key><string>0.2.0</string>\n"
        "  <key>CFBundleExecutable</key><string>Kroos</string>\n"
        "</dict></plist>\n"
    )
    (app_bundle / "Contents" / "Info.plist").write_text(plist, encoding="utf-8")

    launcher = macos_dir / "Kroos"
    cmd_str = f'cd \\"{PROJECT_ROOT}\\" && \\"{exe}\\" {mode}'
    launcher_script = (
        "#!/bin/bash\n"
        f'osascript -e \'tell application "Terminal" to do script "{cmd_str}"\'\n'
        'osascript -e \'tell application "Terminal" to activate\'\n'
    )
    launcher.write_text(launcher_script, encoding="utf-8")
    launcher.chmod(0o755)

    return {
        "ok": True,
        "os": "macOS",
        "cli_command": str(bin_link),
        "app_bundle": str(app_bundle),
        "mode": mode,
    }


def _install_windows_shortcut(mode: str = "voice") -> dict[str, Any]:
    exe = _resolve_kroos_executable()
    bat_path = PROJECT_ROOT / "Kroos.bat"
    bat_content = (
        "@echo off\r\n"
        "title Kroos by elhalc8n\r\n"
        f'cd /d "{PROJECT_ROOT}"\r\n'
        f'"{exe}" {mode} %*\r\n'
    )
    bat_path.write_text(bat_content, encoding="utf-8")

    created: list[str] = [str(bat_path)]
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if ps:
        desktop = Path.home() / "Desktop" / "Kroos (elhalc8n).lnk"
        start_menu = (
            Path(os.environ.get("APPDATA", str(Path.home())))
            / "Microsoft/Windows/Start Menu/Programs/Kroos (elhalc8n).lnk"
        )
        for lnk in (desktop, start_menu):
            lnk.parent.mkdir(parents=True, exist_ok=True)
            ps_script = (
                "$s = (New-Object -ComObject WScript.Shell).CreateShortcut("
                f"'{str(lnk)}'); "
                f"$s.TargetPath = '{str(bat_path)}'; "
                f"$s.WorkingDirectory = '{str(PROJECT_ROOT)}'; "
                "$s.Description = 'Kroos by elhalc8n - Local AI Assistant'; "
                "$s.Save()"
            )
            res = subprocess.run([ps, "-NoProfile", "-Command", ps_script], capture_output=True, check=False)
            if res.returncode == 0:
                created.append(str(lnk))

    return {
        "ok": True,
        "os": "Windows",
        "launcher_bat": str(bat_path),
        "shortcuts": created,
        "mode": mode,
    }


def install_os_shortcut(mode: str = "voice") -> dict[str, Any]:
    """Install native desktop shortcut and CLI launcher for the current OS."""
    target_mode = mode if mode in {"voice", "chat"} else "voice"
    sys_name = platform.system().lower()
    if sys_name == "windows":
        return _install_windows_shortcut(mode=target_mode)
    if sys_name == "darwin":
        return _install_macos_shortcut(mode=target_mode)
    return _install_linux_shortcut(mode=target_mode)
