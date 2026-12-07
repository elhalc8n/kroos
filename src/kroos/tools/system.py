"""Cross-platform system status (psutil) and volume control (Linux, Windows, macOS)."""

from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
from datetime import datetime
from typing import Any

import psutil


CURRENT_OS = platform.system().lower()


def get_system_status() -> dict[str, Any]:
    """Return local time, OS info, CPU, RAM, and battery status across Linux/Windows/macOS."""
    now = datetime.now().astimezone()
    vm = psutil.virtual_memory()
    battery = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None

    info: dict[str, Any] = {
        "ok": True,
        "local_time": now.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "weekday": now.strftime("%A"),
        "os": platform.system(),
        "os_release": platform.release(),
        "arch": platform.machine(),
        "cpu_cores": psutil.cpu_count(logical=True),
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "memory_total_gb": round(vm.total / (1024**3), 2),
        "memory_available_gb": round(vm.available / (1024**3), 2),
        "memory_used_percent": vm.percent,
    }

    if CURRENT_OS == "linux":
        info["session_type"] = os.environ.get("XDG_SESSION_TYPE", "unknown")
        info["desktop"] = os.environ.get("XDG_CURRENT_DESKTOP", "unknown")

    if battery is not None:
        info["battery_percent"] = round(battery.percent, 1)
        info["battery_plugged"] = battery.power_plugged

    return info


def _linux_volume(action: str, amt: int) -> dict[str, Any]:
    if not shutil.which("pactl"):
        return {"ok": False, "error": "Perintah pactl tidak ditemukan di Linux."}

    def _read() -> tuple[int | None, bool | None]:
        vol_out = subprocess.run(["pactl", "get-sink-volume", "@DEFAULT_SINK@"], capture_output=True, text=True, check=False)
        mute_out = subprocess.run(["pactl", "get-sink-mute", "@DEFAULT_SINK@"], capture_output=True, text=True, check=False)
        m = re.search(r"(\d+)%", vol_out.stdout)
        return (int(m.group(1)) if m else None), ("yes" in mute_out.stdout.lower() if mute_out.returncode == 0 else None)

    if action == "set":
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{amt}%"], check=False)
    elif action == "up":
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"+{amt}%"], check=False)
    elif action == "down":
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"-{amt}%"], check=False)
    elif action == "mute":
        subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "1"], check=False)
    elif action == "unmute":
        subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "0"], check=False)
    elif action == "toggle_mute":
        subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"], check=False)

    vol, muted = _read()
    return {"ok": True, "action": action, "volume_percent": vol, "muted": muted}


def _macos_volume(action: str, amt: int) -> dict[str, Any]:
    def _read() -> tuple[int | None, bool | None]:
        out = subprocess.run(["osascript", "-e", "get volume settings"], capture_output=True, text=True, check=False).stdout
        vm = re.search(r"output volume:(\d+)", out)
        mm = re.search(r"output muted:(true|false)", out)
        return (int(vm.group(1)) if vm else None), (mm.group(1) == "true" if mm else None)

    cur_vol, cur_muted = _read()
    base = cur_vol if cur_vol is not None else 50
    if action == "set":
        subprocess.run(["osascript", "-e", f"set volume output volume {amt}"], check=False)
    elif action == "up":
        subprocess.run(["osascript", "-e", f"set volume output volume {min(100, base + amt)}"], check=False)
    elif action == "down":
        subprocess.run(["osascript", "-e", f"set volume output volume {max(0, base - amt)}"], check=False)
    elif action == "mute":
        subprocess.run(["osascript", "-e", "set volume with output muted"], check=False)
    elif action == "unmute":
        subprocess.run(["osascript", "-e", "set volume without output muted"], check=False)
    elif action == "toggle_mute":
        flag = "without" if cur_muted else "with"
        subprocess.run(["osascript", "-e", f"set volume {flag} output muted"], check=False)

    vol, muted = _read()
    return {"ok": True, "action": action, "volume_percent": vol, "muted": muted}


def _windows_volume(action: str, amt: int) -> dict[str, Any]:
    """Adjust Windows volume using PowerShell WScript.Shell media keys (zero extra packages)."""
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if not ps:
        return {"ok": False, "error": "PowerShell tidak ditemukan di Windows."}

    if action == "get":
        return {"ok": True, "note": "Pembacaan angka volume presisi di Windows memerlukan pycaw; aksi up/down/mute tersedia."}

    # Each VK_VOLUME_UP/DOWN key press changes volume by ~2% on Windows
    steps = max(1, round(amt / 2))
    if action == "up":
        script = f"$w=New-Object -ComObject WScript.Shell; 1..{steps} | % {{ $w.SendKeys([char]175) }}"
    elif action == "down":
        script = f"$w=New-Object -ComObject WScript.Shell; 1..{steps} | % {{ $w.SendKeys([char]174) }}"
    elif action in {"mute", "unmute", "toggle_mute"}:
        script = "$w=New-Object -ComObject WScript.Shell; $w.SendKeys([char]173)"
    elif action == "set":
        # Reset down 50 steps then step up to target percent
        up_steps = max(0, round(amt / 2))
        script = (
            "$w=New-Object -ComObject WScript.Shell; "
            "1..50 | % { $w.SendKeys([char]174) }; "
            f"if ({up_steps} -gt 0) {{ 1..{up_steps} | % {{ $w.SendKeys([char]175) }} }}"
        )
    else:
        return {"ok": False, "error": f"Aksi '{action}' tidak dikenal."}

    subprocess.run([ps, "-NoProfile", "-Command", script], capture_output=True, check=False)
    return {"ok": True, "action": action, "target_percent": amt if action == "set" else None}


def control_volume(action: str, value: int = 10) -> dict[str, Any]:
    """Control system audio volume across Linux, macOS, and Windows."""
    act = action.strip().lower()
    if act not in {"get", "set", "up", "down", "mute", "unmute", "toggle_mute"}:
        return {
            "ok": False,
            "error": f"Aksi volume '{action}' tidak dikenal. Gunakan: get, set, up, down, mute, unmute, toggle_mute.",
        }
    amt = max(0, min(int(value), 100))

    if CURRENT_OS == "darwin":
        return _macos_volume(act, amt)
    if CURRENT_OS == "windows":
        return _windows_volume(act, amt)
    return _linux_volume(act, amt)
