"""
    Confirmation step shown when recording stops.

    Both transcripts are displayed. Nothing is sent to the Agent until the user
    approves one of them (or an edited version).
"""

import asyncio
import sys
from dataclasses import dataclass
from typing import Literal

from rich.console import Console
from rich.panel import Panel
from source.speech.asr.transcriber import RawTranscript

console : Console = Console()

DecisionAction = Literal["send", "retry", "quit"]


@dataclass
class ConfirmationDecision:

    action  : DecisionAction
    text    : str = ""
    source  : str = ""           # "polished" | "raw" | "edited"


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


async def _ask(prompt : str, default : str = "") -> str:

    useInteractive : bool = bool(sys.stdin) and sys.stdin.isatty()

    session = _getSession() if useInteractive else None

    if session is not None:

        return await session.prompt_async(prompt, default = default)

    return await asyncio.to_thread(input, prompt)


def _showTranscripts(raw : RawTranscript, polished : str) -> None:

    language : str = (
        f"{ raw.language } ({ raw.languageProbability * 100:.0f}%)"
        if raw.language
        else "unknown"
    )

    console.print()

    console.print(
        Panel(
            raw.text or "[dim](empty)[/dim]",
            title = "[bold yellow]Raw transcript[/bold yellow] [dim]— exactly what was heard[/dim]",
            subtitle = f"[dim]detected language: { language }[/dim]",
            border_style = "yellow",
            padding = (0, 2),
        )
    )

    console.print(
        Panel(
            polished or "[dim](empty)[/dim]",
            title = "[bold green]Polished transcript[/bold green] [dim]— punctuation & readability only[/dim]",
            border_style = "green",
            padding = (0, 2),
        )
    )

    console.print(
        "[bold]Send to the Agent?[/bold]  "
        "[green]Enter/y[/green] polished  •  [yellow]r[/yellow] raw  •  "
        "[cyan]e[/cyan] edit  •  [magenta]n[/magenta] record again  •  [red]q[/red] back to chat"
    )


async def confirmTranscript(raw : RawTranscript, polished : str) -> ConfirmationDecision:

    _showTranscripts(raw = raw, polished = polished)

    while True:

        answer : str = (await _ask("╰─❯ ")).strip().lower()

        if answer in ("", "y", "yes", "p", "polished"):

            if polished.strip():

                return ConfirmationDecision("send", polished.strip(), "polished")

            console.print("[yellow]The transcript is empty. Choose n to record again.[/yellow]")

            continue

        if answer in ("r", "raw"):

            if raw.text.strip():

                return ConfirmationDecision("send", raw.text.strip(), "raw")

            console.print("[yellow]The raw transcript is empty.[/yellow]")

            continue

        if answer in ("e", "edit"):

            edited : str = (await _ask("edit ❯ ", default = polished or raw.text)).strip()

            if not edited:

                console.print("[yellow]Edited text is empty - nothing to send.[/yellow]")

                continue

            console.print(Panel(edited, title = "[bold cyan]Edited transcript[/bold cyan]", border_style = "cyan"))

            confirm : str = (await _ask("Send this? [Enter/y = send, anything else = cancel]: ")).strip().lower()

            if confirm in ("", "y", "yes"):

                return ConfirmationDecision("send", edited, "edited")

            continue

        if answer in ("n", "no", "again", "retry"):

            return ConfirmationDecision("retry")

        if answer in ("q", "quit", "exit", "chat"):

            return ConfirmationDecision("quit")

        console.print("[dim]Please choose: Enter/y, r, e, n or q.[/dim]")
