"""Cross-platform unit tests for Kroos by elhalc8n."""

from __future__ import annotations

from pathlib import Path

from kroos.config import KroosConfig
from kroos.tools import build_default_registry
from kroos.tools.apps import DesktopApp, find_matching_app, list_installed_apps
from kroos.tools.projects import list_projects_status
from kroos.tools.system import get_system_status
from kroos.voice.tts import _clean_for_speech


def test_default_registry_schemas() -> None:
    cfg = KroosConfig.load()
    registry = build_default_registry(cfg)
    names = set(registry.list_names())
    assert {
        "open_application",
        "list_installed_apps",
        "open_url",
        "get_system_status",
        "control_volume",
        "check_projects",
    }.issubset(names)

    schemas = registry.schemas()
    assert len(schemas) == len(names)
    for item in schemas:
        assert item["type"] == "function"
        assert "name" in item["function"]


def test_find_matching_app_aliases() -> None:
    sample_apps = [
        DesktopApp(name="Visual Studio Code", desktop_id="code", exec_cmd="code %F", path=Path("/tmp/code.desktop")),
        DesktopApp(name="Google Chrome", desktop_id="google-chrome", exec_cmd="google-chrome %U", path=Path("/tmp/chrome.desktop")),
        DesktopApp(name="Safari", desktop_id="safari", exec_cmd="/Applications/Safari.app", path=Path("/Applications/Safari.app")),
    ]
    assert find_matching_app("vscode", apps=sample_apps).desktop_id == "code"
    assert find_matching_app("chrome", apps=sample_apps).desktop_id == "google-chrome"
    assert find_matching_app("safari", apps=sample_apps).desktop_id == "safari"
    assert find_matching_app("aplikasi-tidak-ada", apps=sample_apps) is None


def test_system_status_tool() -> None:
    res = get_system_status()
    assert res["ok"] is True
    assert res["cpu_cores"] >= 1
    assert "os" in res
    assert "memory_total_gb" in res
    assert "local_time" in res


def test_list_installed_apps_runs() -> None:
    res = list_installed_apps(limit=5)
    assert res["ok"] is True
    assert isinstance(res["apps"], list)


def test_projects_status_on_temp_dir(tmp_path: Path) -> None:
    (tmp_path / "demo-project").mkdir()
    res = list_projects_status(tmp_path)
    assert res["ok"] is True
    assert res["count"] == 1
    assert res["projects"][0]["name"] == "demo-project"
    assert res["projects"][0]["is_git"] is False


def test_clean_for_speech_strips_markdown() -> None:
    raw = "Halo **Peno**, cek `app-lab` di [GitHub](https://github.com)!"
    assert _clean_for_speech(raw) == "Halo Peno, cek app-lab di GitHub!"


def test_server_runtime_health_payload() -> None:
    from kroos.server import KroosRuntime

    rt = KroosRuntime()
    payload = rt.health_payload()
    assert payload["ok"] is True
    assert "ollama" in payload
    assert "system" in payload
