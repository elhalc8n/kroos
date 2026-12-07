"""Default Phase 1 toolset registration for Kroos by elhalc8n."""

from __future__ import annotations

from functools import partial

from kroos.config import KroosConfig
from kroos.tools.apps import list_installed_apps, open_application, open_url
from kroos.tools.projects import list_projects_status
from kroos.tools.registry import ToolRegistry
from kroos.tools.system import control_volume, get_system_status


def build_default_registry(config: KroosConfig) -> ToolRegistry:
    registry = ToolRegistry()

    registry.register(
        name="open_application",
        description="Membuka aplikasi desktop (Linux, Windows, macOS) berdasarkan nama (contoh: chrome, vscode, terminal, firefox, files, postman).",
        parameters={
            "type": "object",
            "properties": {
                "app_name": {
                    "type": "string",
                    "description": "Nama aplikasi yang ingin dibuka.",
                }
            },
            "required": ["app_name"],
        },
        handler=open_application,
    )

    registry.register(
        name="list_installed_apps",
        description="Mencari atau menampilkan daftar aplikasi desktop yang terpasang di sistem.",
        parameters={
            "type": "object",
            "properties": {
                "filter_text": {
                    "type": "string",
                    "description": "Kata kunci opsional untuk menyaring nama aplikasi.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Jumlah maksimal aplikasi yang ditampilkan (default 25).",
                },
            },
        },
        handler=list_installed_apps,
    )

    registry.register(
        name="open_url",
        description="Membuka alamat website (URL) atau folder lokal dengan aplikasi default sistem.",
        parameters={
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "URL website (misal https://github.com) atau path lokal.",
                }
            },
            "required": ["url"],
        },
        handler=open_url,
    )

    registry.register(
        name="get_system_status",
        description="Melihat jam/tanggal lokal saat ini, sistem operasi, CPU, sisa RAM, dan baterai.",
        parameters={"type": "object", "properties": {}},
        handler=get_system_status,
    )

    registry.register(
        name="control_volume",
        description="Mengatur atau mengecek volume audio sistem (get, set, up, down, mute, unmute, toggle_mute).",
        parameters={
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["get", "set", "up", "down", "mute", "unmute", "toggle_mute"],
                    "description": "Aksi pengaturan volume.",
                },
                "value": {
                    "type": "integer",
                    "description": "Nilai persen volume (0-100) untuk aksi set/up/down. Default 10.",
                },
            },
            "required": ["action"],
        },
        handler=control_volume,
    )

    registry.register(
        name="check_projects",
        description="Mengecek daftar proyek terbaru di folder Projects beserta status Git (branch, file belum di-commit, commit terakhir).",
        parameters={
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "Nama proyek spesifik (opsional). Kosongkan untuk melihat semua proyek terbaru.",
                }
            },
        },
        handler=partial(list_projects_status, config.projects_dir),
    )

    return registry
