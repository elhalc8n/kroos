"""Local Ollama chat & tool-calling orchestration loop for Kroos."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

import httpx

from kroos.brain.prompts import build_system_prompt
from kroos.config import KroosConfig
from kroos.tools.registry import ToolRegistry


@dataclass
class ToolEvent:
    name: str
    arguments: dict[str, Any]
    result: dict[str, Any]


@dataclass
class AssistantReply:
    text: str
    tool_events: list[ToolEvent] = field(default_factory=list)


class KroosBrain:
    """Conversational orchestrator backed by local Ollama `/api/chat`."""

    def __init__(self, config: KroosConfig, registry: ToolRegistry) -> None:
        self.config = config
        self.registry = registry
        self.messages: list[dict[str, Any]] = [
            {"role": "system", "content": build_system_prompt(config)}
        ]

    def reset_history(self) -> None:
        self.messages = [self.messages[0]]

    def health_check(self) -> dict[str, Any]:
        """Check whether Ollama server is reachable and the configured model is pulled."""
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(f"{self.config.ollama_base_url}/api/tags")
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            return {
                "ok": False,
                "reachable": False,
                "model_available": False,
                "models": [],
                "error": str(exc),
            }

        models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
        target = self.config.ollama_model
        available = any(m == target or m.startswith(f"{target}:") for m in models)
        return {
            "ok": available,
            "reachable": True,
            "model_available": available,
            "models": models,
            "configured_model": target,
        }

    def chat(
        self,
        user_text: str,
        max_tool_rounds: int = 4,
        on_tool_call: Callable[[ToolEvent], None] | None = None,
    ) -> AssistantReply:
        """Send user input to Ollama, execute any requested tools, and return the final reply."""
        self.messages.append({"role": "user", "content": user_text})
        tool_events: list[ToolEvent] = []
        tools_schema = self.registry.schemas()

        with httpx.Client(timeout=self.config.ollama_timeout_sec) as client:
            for _ in range(max_tool_rounds + 1):
                payload: dict[str, Any] = {
                    "model": self.config.ollama_model,
                    "messages": self.messages,
                    "tools": tools_schema,
                    "stream": False,
                    "options": {"temperature": 0.2},
                }
                resp = client.post(f"{self.config.ollama_base_url}/api/chat", json=payload)
                resp.raise_for_status()
                message = resp.json().get("message", {})

                tool_calls = message.get("tool_calls") or []
                assistant_msg: dict[str, Any] = {
                    "role": "assistant",
                    "content": message.get("content", ""),
                }
                if tool_calls:
                    assistant_msg["tool_calls"] = tool_calls
                self.messages.append(assistant_msg)

                if not tool_calls:
                    reply_text = (message.get("content") or "").strip()
                    return AssistantReply(text=reply_text, tool_events=tool_events)

                for call in tool_calls:
                    fn = call.get("function") or {}
                    fn_name = fn.get("name", "")
                    fn_args = fn.get("arguments") or {}
                    result = self.registry.execute(fn_name, fn_args)

                    event = ToolEvent(
                        name=fn_name,
                        arguments=fn_args if isinstance(fn_args, dict) else {"raw": fn_args},
                        result=result,
                    )
                    tool_events.append(event)
                    if on_tool_call is not None:
                        on_tool_call(event)

                    self.messages.append(
                        {
                            "role": "tool",
                            "tool_name": fn_name,
                            "content": json.dumps(result, ensure_ascii=False),
                        }
                    )

        return AssistantReply(
            text="Batas maksimum eksekusi tool tercapai. Silakan ulangi perintah lebih spesifik.",
            tool_events=tool_events,
        )
