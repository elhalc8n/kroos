"""Interactive CLI for Kroos by elhalc8n (text, voice, doctor, tools)."""

from __future__ import annotations

import argparse
import json
import platform
import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from kroos import __version__
from kroos.brain import KroosBrain, ToolEvent
from kroos.config import KroosConfig
from kroos.ears import KroosEars
from kroos.server import serve_forever
from kroos.shortcuts import install_os_shortcut
from kroos.tools import build_default_registry
from kroos.voice import KroosVoice


console = Console()


def _render_banner(config: KroosConfig, mode: str) -> None:
    console.print(
        Panel.fit(
            f"[bold cyan]◈ falc8n // {config.assistant_name} by elhalc8n[/bold cyan]  [dim]v{__version__} ({platform.system()})[/dim]\n"
            f"Mode: [bold]{mode}[/bold] | Model: [green]{config.ollama_model}[/green] | "
            f"STT: [yellow]{config.whisper_model}[/yellow] | "
            f"TTS: {'[green]aktif[/green]' if config.tts_enabled else '[dim]nonaktif[/dim]'}",
            border_style="cyan",
        )
    )


def run_doctor(config: KroosConfig) -> int:
    """Diagnose local dependencies: Ollama, model, audio recorder, player, Piper voice."""
    registry = build_default_registry(config)
    brain = KroosBrain(config, registry)
    ears = KroosEars(config)
    voice = KroosVoice(config)

    ollama = brain.health_check()

    table = Table(title="Kroos by elhalc8n — System Doctor", show_lines=True)
    table.add_column("Komponen", style="bold")
    table.add_column("Status")
    table.add_column("Detail / Saran")

    table.add_row(
        "Ollama Server",
        "[green]OK[/green]" if ollama["reachable"] else "[red]BELUM AKTIF[/red]",
        config.ollama_base_url if ollama["reachable"] else "Instal Ollama lalu jalankan: ollama serve",
    )
    table.add_row(
        f"Model ({config.ollama_model})",
        "[green]OK[/green]" if ollama["model_available"] else "[yellow]BELUM DIUNDUH[/yellow]",
        f"Tersedia: {', '.join(ollama['models']) or '-'}"
        if ollama["model_available"]
        else f"Jalankan: ollama pull {config.ollama_model}",
    )
    rec = ears.recorder_binary()
    table.add_row(
        "Audio Recorder (Mic)",
        "[green]OK[/green]" if rec else "[red]TIDAK ADA[/red]",
        rec or "Pasang pipewire-utils atau alsa-utils",
    )
    player = voice.player_binary()
    table.add_row(
        "Audio Player (Speaker)",
        "[green]OK[/green]" if player else "[red]TIDAK ADA[/red]",
        player or "Pasang pulseaudio-utils / pipewire-pulse",
    )
    voice_ok = config.piper_voice_model.exists()
    table.add_row(
        "Piper Voice (ID)",
        "[green]OK[/green]" if voice_ok else "[yellow]BELUM DIUNDUH[/yellow]",
        str(config.piper_voice_model)
        if voice_ok
        else "Unduh dengan: .venv/bin/python -m piper_tts.download_voices id_ID-news_tts-medium --download-dir models",
    )
    table.add_row(
        "Folder Projects",
        "[green]OK[/green]" if config.projects_dir.exists() else "[red]TIDAK ADA[/red]",
        str(config.projects_dir),
    )
    table.add_row(
        "Tools Terdaftar",
        f"[green]{len(registry.list_names())} tools[/green]",
        ", ".join(registry.list_names()),
    )

    console.print(table)
    return 0 if ollama["ok"] else 1


def _print_tool_event(event: ToolEvent) -> None:
    status = "[green]OK[/green]" if event.result.get("ok") else "[red]GAGAL[/red]"
    args_str = json.dumps(event.arguments, ensure_ascii=False)
    console.print(f"  [dim]⚙ Tool[/dim] [cyan]{event.name}[/cyan]({args_str}) -> {status}")


def run_chat_loop(config: KroosConfig, voice_mode: bool = False) -> int:
    registry = build_default_registry(config)
    brain = KroosBrain(config, registry)
    ears = KroosEars(config)
    voice = KroosVoice(config)

    _render_banner(config, mode="Voice (Push-to-Talk)" if voice_mode else "Text CLI")

    health = brain.health_check()
    if not health["reachable"]:
        console.print(
            "[red]Ollama belum berjalan.[/red] Jalankan dulu [bold]ollama serve[/bold] "
            "atau cek [bold]kroos doctor[/bold].\n"
            "[dim]Tip: Anda tetap bisa mengetes tool langsung dengan perintah: kroos exec <tool> '{...}'[/dim]"
        )
        return 1
    if not health["model_available"]:
        console.print(
            f"[yellow]Model '{config.ollama_model}' belum tersedia di Ollama.[/yellow]\n"
            f"Jalankan: [bold]ollama pull {config.ollama_model}[/bold]"
        )
        return 1

    if voice_mode and not voice.is_ready():
        console.print(
            "[yellow]Catatan:[/yellow] Model suara Piper belum diunduh, balasan akan ditampilkan sebagai teks. "
            "Jalankan [bold]kroos doctor[/bold] untuk melihat perintah unduh suara Indonesia."
        )

    console.print("[dim]Ketik '/reset' untuk reset obrolan, '/voice' ganti mode, atau '/exit' untuk keluar.[/dim]\n")

    while True:
        try:
            if voice_mode:
                cmd = input("[Tekan ENTER untuk bicara, atau ketik perintah /exit] > ").strip()
                if cmd in {"/exit", "/quit"}:
                    break
                if cmd == "/reset":
                    brain.reset_history()
                    console.print("[dim]Riwayat percakapan direset.[/dim]")
                    continue
                if cmd == "/text":
                    voice_mode = False
                    console.print("[dim]Beralih ke mode teks.[/dim]")
                    continue
                if cmd:
                    user_text = cmd
                else:
                    wav_path = ears.record_once_to_temp()
                    if wav_path is None:
                        console.print("[yellow]Suara tidak terdengar jelas, coba ulangi.[/yellow]")
                        continue
                    try:
                        with console.status(
                            f"[yellow]Mentranskripsi suara (Whisper {config.whisper_model})...[/yellow]"
                        ):
                            user_text = ears.transcribe_file(wav_path)
                    finally:
                        wav_path.unlink(missing_ok=True)
                    if not user_text:
                        console.print("[yellow]Suara tidak terdengar jelas, coba ulangi.[/yellow]")
                        continue
                    console.print(f"[bold green]{config.user_name} (suara):[/bold green] {user_text}")
            else:
                user_text = console.input(f"[bold green]{config.user_name}[/bold green] > ").strip()
                if not user_text:
                    continue
                if user_text in {"/exit", "/quit"}:
                    break
                if user_text == "/reset":
                    brain.reset_history()
                    console.print("[dim]Riwayat percakapan direset.[/dim]")
                    continue
                if user_text == "/voice":
                    voice_mode = True
                    console.print("[dim]Beralih ke mode suara (Push-to-Talk).[/dim]")
                    continue
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Sampai jumpa.[/dim]")
            break

        try:
            with console.status(f"[cyan]{config.assistant_name} sedang berpikir...[/cyan]"):
                reply = brain.chat(user_text, on_tool_call=_print_tool_event)
        except Exception as exc:
            console.print(f"[red]Error memanggil Ollama:[/red] {exc}")
            continue

        console.print(f"\n[bold cyan]{config.assistant_name}:[/bold cyan] {reply.text}\n")
        if voice_mode and reply.text:
            voice.speak(reply.text)

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="kroos",
        description="Kroos by elhalc8n — Local Linux desktop AI assistant",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("doctor", help="Cek kesiapan Ollama, mikrofon, speaker, dan Piper TTS")
    sub.add_parser("chat", help="Mulai sesi interaktif mode teks")
    sub.add_parser("voice", help="Mulai sesi interaktif mode suara (Push-to-Talk)")
    sub.add_parser("tools", help="Tampilkan daftar tool desktop yang tersedia")

    sc_p = sub.add_parser(
        "install-shortcut",
        help="Buat shortcut desktop & perintah CLI global sesuai OS (Linux/Windows/macOS)",
    )
    sc_p.add_argument(
        "--mode",
        choices=["voice", "chat"],
        default="voice",
        help="Mode default saat shortcut dibuka (default: voice)",
    )

    srv_p = sub.add_parser("serve", help="Jalankan server HTTP lokal untuk Tauri Radial HUD")
    srv_p.add_argument("--host", default="127.0.0.1", help="Host bind (default 127.0.0.1)")
    srv_p.add_argument("--port", type=int, default=8765, help="Port HTTP lokal (default 8765)")

    exec_p = sub.add_parser("exec", help="Jalankan satu tool langsung tanpa LLM (untuk testing cepat)")
    exec_p.add_argument("tool_name", help="Nama tool (mis. get_system_status, check_projects, open_application)")
    exec_p.add_argument("args_json", nargs="?", default="{}", help="Argumen JSON (default '{}')")

    args = parser.parse_args(argv)
    config = KroosConfig.load()

    if args.command == "doctor":
        return run_doctor(config)
    if args.command == "install-shortcut":
        res = install_os_shortcut(mode=args.mode)
        console.print_json(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if args.command == "serve":
        return serve_forever(host=args.host, port=args.port)
    if args.command == "tools":
        registry = build_default_registry(config)
        for spec_schema in registry.schemas():
            fn = spec_schema["function"]
            console.print(f"- [bold cyan]{fn['name']}[/bold cyan]: {fn['description']}")
        return 0
    if args.command == "exec":
        registry = build_default_registry(config)
        res = registry.execute(args.tool_name, args.args_json)
        console.print_json(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if args.command == "voice":
        return run_chat_loop(config, voice_mode=True)

    return run_chat_loop(config, voice_mode=False)


if __name__ == "__main__":
    sys.exit(main())
