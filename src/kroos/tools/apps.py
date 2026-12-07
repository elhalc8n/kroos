"""Cross-platform desktop application discovery, launching, and URL opener (Linux, Windows, macOS)."""

from __future__ import annotations

import configparser
import os
import platform
import shlex
import shutil
import subprocess
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Any


CURRENT_OS = platform.system().lower()  # 'linux', 'windows', 'darwin'

LINUX_DESKTOP_DIRS = [
    Path("/usr/share/applications"),
    Path("/usr/local/share/applications"),
    Path.home() / ".local/share/applications",
    Path("/var/lib/flatpak/exports/share/applications"),
    Path.home() / ".local/share/flatpak/exports/share/applications",
]

MACOS_APP_DIRS = [
    Path("/Applications"),
    Path("/System/Applications"),
    Path.home() / "Applications",
]

APP_ALIASES: dict[str, list[str]] = {
    "chrome": ["google chrome", "google-chrome", "chromium", "chrome"],
    "browser": ["google chrome", "google-chrome", "microsoft edge", "safari", "firefox", "brave"],
    "edge": ["microsoft edge", "msedge"],
    "firefox": ["firefox"],
    "safari": ["safari"],
    "vscode": ["visual studio code", "code"],
    "vs code": ["visual studio code", "code"],
    "code": ["visual studio code", "code"],
    "terminal": ["cosmic-term", "windows terminal", "wt", "terminal", "iterm", "gnome-terminal", "alacritty", "kitty"],
    "files": ["cosmic-files", "file explorer", "explorer", "finder", "nautilus", "thunar"],
    "file manager": ["cosmic-files", "file explorer", "explorer", "finder", "nautilus"],
    "notepad": ["notepad"],
    "calculator": ["calculator", "calc", "gnome-calculator"],
    "kalkulator": ["calculator", "calc", "gnome-calculator"],
    "postman": ["postman"],
    "spotify": ["spotify"],
    "telegram": ["telegram"],
    "whatsapp": ["whatsapp"],
    "thunderbird": ["thunderbird"],
    "settings": ["cosmic-settings", "system settings", "settings", "gnome-control-center"],
}


@dataclass(frozen=True)
class DesktopApp:
    name: str
    desktop_id: str
    exec_cmd: str
    path: Path


def _clean_exec(exec_line: str) -> list[str]:
    tokens = shlex.split(exec_line)
    return [t for t in tokens if not (len(t) == 2 and t.startswith("%"))]


def _discover_linux_apps() -> list[DesktopApp]:
    apps: list[DesktopApp] = []
    seen_ids: set[str] = set()
    for base_dir in LINUX_DESKTOP_DIRS:
        if not base_dir.exists():
            continue
        for entry in sorted(base_dir.glob("*.desktop")):
            desktop_id = entry.stem
            if desktop_id in seen_ids:
                continue
            parser = configparser.ConfigParser(interpolation=None)
            try:
                parser.read(entry, encoding="utf-8")
            except Exception:
                continue
            if "Desktop Entry" not in parser:
                continue
            section = parser["Desktop Entry"]
            if section.get("NoDisplay", "false").lower() == "true":
                continue
            if section.get("Hidden", "false").lower() == "true":
                continue
            name = section.get("Name", "").strip()
            exec_cmd = section.get("Exec", "").strip()
            if not name or not exec_cmd:
                continue
            seen_ids.add(desktop_id)
            apps.append(DesktopApp(name=name, desktop_id=desktop_id, exec_cmd=exec_cmd, path=entry))
    return apps


def _discover_macos_apps() -> list[DesktopApp]:
    apps: list[DesktopApp] = []
    seen_ids: set[str] = set()
    for base_dir in MACOS_APP_DIRS:
        if not base_dir.exists():
            continue
        for entry in sorted(base_dir.glob("*.app")):
            app_id = entry.stem.lower()
            if app_id in seen_ids:
                continue
            seen_ids.add(app_id)
            apps.append(DesktopApp(name=entry.stem, desktop_id=app_id, exec_cmd=str(entry), path=entry))
    return apps


def _discover_windows_apps() -> list[DesktopApp]:
    apps: list[DesktopApp] = []
    seen_ids: set[str] = set()
    roots = []
    appdata = os.environ.get("APPDATA")
    programdata = os.environ.get("PROGRAMDATA")
    if appdata:
        roots.append(Path(appdata) / "Microsoft/Windows/Start Menu/Programs")
    if programdata:
        roots.append(Path(programdata) / "Microsoft/Windows/Start Menu/Programs")

    for base_dir in roots:
        if not base_dir.exists():
            continue
        for entry in sorted(base_dir.rglob("*.lnk")):
            app_id = entry.stem.lower()
            if app_id in seen_ids or "uninstall" in app_id:
                continue
            seen_ids.add(app_id)
            apps.append(DesktopApp(name=entry.stem, desktop_id=app_id, exec_cmd=str(entry), path=entry))
    return apps


def discover_desktop_apps(os_name: str | None = None) -> list[DesktopApp]:
    """Scan installed GUI applications for the active operating system."""
    target_os = (os_name or CURRENT_OS).lower()
    if target_os == "windows":
        return _discover_windows_apps()
    if target_os == "darwin":
        return _discover_macos_apps()
    return _discover_linux_apps()


def find_matching_app(query: str, apps: list[DesktopApp] | None = None) -> DesktopApp | None:
    """Find best matching installed application for a spoken/typed name."""
    q = query.strip().lower()
    if not q:
        return None

    catalog = apps if apps is not None else discover_desktop_apps()
    search_terms = [q] + APP_ALIASES.get(q, [])

    for term in search_terms:
        for app in catalog:
            if app.desktop_id.lower() == term or app.name.lower() == term:
                return app

    for term in search_terms:
        for app in catalog:
            if term in app.name.lower() or term in app.desktop_id.lower():
                return app

    return None


def _spawn_detached(argv: list[str]) -> None:
    kwargs: dict[str, Any] = {
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if CURRENT_OS == "windows":
        kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen(argv, **kwargs)


def open_application(app_name: str) -> dict[str, Any]:
    """Launch an installed desktop application on Linux, Windows, or macOS."""
    match = find_matching_app(app_name)

    if CURRENT_OS == "windows":
        if match is not None and hasattr(os, "startfile"):
            os.startfile(str(match.path))  # type: ignore[attr-defined]
            return {"ok": True, "launched": match.name, "method": "startfile"}
        candidates = [app_name.strip().lower()] + APP_ALIASES.get(app_name.strip().lower(), [])
        for candidate in candidates:
            binary = shutil.which(candidate)
            if binary:
                _spawn_detached([binary])
                return {"ok": True, "launched": candidate, "method": "path"}
        return {"ok": False, "error": f"Aplikasi '{app_name}' tidak ditemukan di Windows Start Menu maupun PATH."}

    if CURRENT_OS == "darwin":
        target_name = match.name if match is not None else app_name.strip()
        res = subprocess.run(["open", "-a", target_name], capture_output=True, text=True, check=False)
        if res.returncode == 0:
            return {"ok": True, "launched": target_name, "method": "open -a"}
        return {"ok": False, "error": f"Aplikasi '{app_name}' tidak ditemukan di macOS: {res.stderr.strip()}"}

    # Linux
    if match is not None:
        if shutil.which("gtk-launch"):
            _spawn_detached(["gtk-launch", match.desktop_id])
            return {"ok": True, "launched": match.name, "desktop_id": match.desktop_id, "method": "gtk-launch"}
        argv = _clean_exec(match.exec_cmd)
        if argv:
            _spawn_detached(argv)
            return {"ok": True, "launched": match.name, "desktop_id": match.desktop_id, "method": "exec"}

    candidates = [app_name.strip().lower()] + APP_ALIASES.get(app_name.strip().lower(), [])
    for candidate in candidates:
        binary = shutil.which(candidate)
        if binary:
            _spawn_detached([binary])
            return {"ok": True, "launched": candidate, "method": "path"}

    return {
        "ok": False,
        "error": f"Aplikasi '{app_name}' tidak ditemukan di daftar aplikasi desktop maupun PATH.",
    }


def list_installed_apps(filter_text: str = "", limit: int = 25) -> dict[str, Any]:
    """List installed GUI applications, optionally filtered by keyword."""
    apps = discover_desktop_apps()
    q = filter_text.strip().lower()
    if q:
        apps = [a for a in apps if q in a.name.lower() or q in a.desktop_id.lower()]
    return {
        "ok": True,
        "os": platform.system(),
        "total_matched": len(apps),
        "apps": [{"name": a.name, "id": a.desktop_id} for a in apps[: max(1, min(limit, 50))]],
    }


def open_url(url: str) -> dict[str, Any]:
    """Open a web URL or local path in the OS default handler."""
    target = url.strip()
    if not target:
        return {"ok": False, "error": "URL tidak boleh kosong."}
    is_local_path = Path(target).expanduser().exists()
    if "://" not in target and not is_local_path:
        target = f"https://{target}"

    if CURRENT_OS == "windows" and hasattr(os, "startfile"):
        os.startfile(target)  # type: ignore[attr-defined]
        return {"ok": True, "opened": target}
    if CURRENT_OS == "darwin":
        _spawn_detached(["open", target])
        return {"ok": True, "opened": target}
    if CURRENT_OS == "linux" and shutil.which("xdg-open"):
        _spawn_detached(["xdg-open", target])
        return {"ok": True, "opened": target}

    webbrowser.open(target)
    return {"ok": True, "opened": target}
