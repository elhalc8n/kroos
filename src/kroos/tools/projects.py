"""Workspace & Git monitoring tool for ~/Projects."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


def _git_info(repo_dir: Path) -> dict[str, Any]:
    if not (repo_dir / ".git").exists():
        return {"is_git": False}

    branch = subprocess.run(
        ["git", "-C", str(repo_dir), "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()

    status_lines = [
        line
        for line in subprocess.run(
            ["git", "-C", str(repo_dir), "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.splitlines()
        if line.strip()
    ]

    last_commit = subprocess.run(
        ["git", "-C", str(repo_dir), "log", "-n", "1", "--oneline"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()

    return {
        "is_git": True,
        "branch": branch or "unknown",
        "dirty_files_count": len(status_lines),
        "dirty_files_sample": status_lines[:8],
        "last_commit": last_commit,
    }


def list_projects_status(projects_dir: Path, project_name: str = "") -> dict[str, Any]:
    """Inspect projects inside PROJECTS_DIR with their Git branch, dirty file count, and last commit."""
    if not projects_dir.exists():
        return {"ok": False, "error": f"Folder proyek tidak ditemukan: {projects_dir}"}

    target = project_name.strip().lower()
    dirs = [d for d in projects_dir.iterdir() if d.is_dir() and not d.name.startswith(".")]
    dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    if target:
        dirs = [d for d in dirs if target in d.name.lower()]

    summaries = []
    for d in dirs[:15]:
        info = _git_info(d)
        summaries.append(
            {
                "name": d.name,
                "path": str(d),
                **info,
            }
        )

    return {
        "ok": True,
        "projects_dir": str(projects_dir),
        "count": len(summaries),
        "projects": summaries,
    }
