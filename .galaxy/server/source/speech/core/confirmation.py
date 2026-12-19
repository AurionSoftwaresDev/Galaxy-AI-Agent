"""Confirmation step for the unchanged local ASR transcript."""

import asyncio
import sys
from dataclasses import dataclass
from typing import Literal

from rich.console import Console
from rich.panel import Panel

from source.speech.asr.transcriber import RawTranscript

console = Console()

DecisionAction = Literal["send", "retry", "quit"]


@dataclass
class ConfirmationDecision:
    action: DecisionAction
    text: str = ""
    source: str = ""  # "asr" | "edited"


_session = None


def _getSession():
    global _session

    if _session is not None:
        return _session

    try:
        from prompt_toolkit import PromptSession

        _session = PromptSession()
    except Exception:
        _session = None

    return _session


async def _ask(prompt: str, default: str = "") -> str:
    useInteractive = bool(sys.stdin) and sys.stdin.isatty()
    session = _getSession() if useInteractive else None

    if session is not None:
        return await session.prompt_async(prompt, default=default)

    return await asyncio.to_thread(input, prompt)


def _showTranscript(raw: RawTranscript) -> None:
    language = (
        f"{raw.language} ({raw.languageProbability * 100:.0f}%)"
        if raw.language
        else "unknown"
    )

    console.print()
    console.print(
        Panel(
            raw.text or "[dim](empty)[/dim]",
            title="[bold yellow]Recognized transcript[/bold yellow]",
            subtitle=f"[dim]Whisper detected: {language} · model output, unchanged[/dim]",
            border_style="yellow",
            padding=(0, 2),
        )
    )
    console.print(
        "[bold]Send to the Agent?[/bold]  "
        "[green]Enter/y[/green] send  •  [cyan]e[/cyan] edit  •  "
        "[magenta]n[/magenta] record again  •  [red]q[/red] back to chat"
    )


async def confirmTranscript(raw: RawTranscript) -> ConfirmationDecision:
    """Let the user approve or edit Whisper's transcript without rewriting it."""
    _showTranscript(raw)

    while True:
        answer = (await _ask("╰─❯ ")).strip().lower()

        if answer in ("", "y", "yes", "send"):
            if raw.text.strip():
                return ConfirmationDecision("send", raw.text.strip(), "asr")

            console.print(
                "[yellow]The transcript is empty. Choose n to record again.[/yellow]"
            )
            continue

        if answer in ("e", "edit"):
            edited = (await _ask("edit ❯ ", default=raw.text)).strip()

            if not edited:
                console.print(
                    "[yellow]Edited text is empty - nothing to send.[/yellow]"
                )
                continue

            console.print(
                Panel(
                    edited,
                    title="[bold cyan]Edited transcript[/bold cyan]",
                    border_style="cyan",
                )
            )
            confirm = (
                (await _ask("Send this? [Enter/y = send, anything else = cancel]: "))
                .strip()
                .lower()
            )

            if confirm in ("", "y", "yes"):
                return ConfirmationDecision("send", edited, "edited")
            continue

        if answer in ("n", "no", "again", "retry"):
            return ConfirmationDecision("retry")

        if answer in ("q", "quit", "exit", "chat"):
            return ConfirmationDecision("quit")

        console.print("[dim]Please choose: Enter/y, e, n or q.[/dim]")
