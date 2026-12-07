"""Tool registry producing Ollama-compatible JSON schemas and safe dispatch."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    handler: Callable[..., dict[str, Any]]

    def to_ollama_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    """Holds callable desktop tools and dispatches tool invocations safely."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any],
        handler: Callable[..., dict[str, Any]],
    ) -> None:
        self._tools[name] = ToolSpec(
            name=name,
            description=description,
            parameters=parameters,
            handler=handler,
        )

    def schemas(self) -> list[dict[str, Any]]:
        return [spec.to_ollama_schema() for spec in self._tools.values()]

    def list_names(self) -> list[str]:
        return list(self._tools.keys())

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def execute(self, name: str, arguments: dict[str, Any] | str | None = None) -> dict[str, Any]:
        spec = self._tools.get(name)
        if spec is None:
            return {"ok": False, "error": f"Tool '{name}' tidak dikenal."}

        parsed_args: dict[str, Any] = {}
        if isinstance(arguments, str) and arguments.strip():
            try:
                parsed_args = json.loads(arguments)
            except json.JSONDecodeError as exc:
                return {"ok": False, "error": f"Argumen JSON tidak valid: {exc}"}
        elif isinstance(arguments, dict):
            parsed_args = arguments

        try:
            return spec.handler(**parsed_args)
        except TypeError as exc:
            return {"ok": False, "error": f"Parameter tidak cocok untuk '{name}': {exc}"}
        except Exception as exc:
            return {"ok": False, "error": f"Gagal menjalankan '{name}': {exc}"}
