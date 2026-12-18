"""
    Speech mode orchestration - the only entry point runAgent.py needs.

        record  ->  local ASR (raw transcript)  ->  polish (separate text)
                ->  user confirmation           ->  existing Agent turn
                ->  Chat History + agent memory ->  text reply + local TTS

    The Agent turn is the SAME code chat mode uses (chat.agentChat.runAgentTurn):
    same history, tools, provider fallback dialog and agent-memory saving.
"""

import asyncio

from rich.console import Console

from source.speech.core import speechState
from source.speech.asr.audioRecorder import (
    AudioUnavailableError,
    checkMicrophone,
    recordUtterance,
)
from source.speech.core.confirmation import ConfirmationDecision, confirmTranscript
from source.speech.core.speechChatHistory import SpeechChatHistory
from source.speech.core.speechConfig import SpeechConfig, loadSpeechConfig
from source.speech.tts.textToSpeech import installHint, isTextToSpeechAvailable, speak
from source.speech.asr.transcriber import (
    RawTranscript,
    SpeechModelUnavailableError,
    loadModel,
    transcribe,
)
from source.speech.asr.transcriptPolisher import polishTranscript
from source.utils.logger import logger

console : Console = Console()


def _missingPythonPackages() -> list[str]:

    missing : list[str] = []

    for module, package in (
        ("numpy", "numpy"),
        ("sounddevice", "sounddevice"),
        ("faster_whisper", "faster-whisper"),
    ):

        try:

            __import__(module)

        except Exception:

            missing.append(package)

    return missing


async def _askContinue() -> bool:

    """ After each turn: Enter = record again, q = back to chat. """

    from source.speech.core.confirmation import _ask

    console.print(
        "\n[bold cyan]●[/bold cyan] [dim]Press[/dim] [green]Enter[/green] [dim]to speak again, "
        "or type[/dim] [red]q[/red] [dim]to return to chat mode "
        "(Ctrl/Cmd+Alt+S silences the spoken reply)[/dim]"
    )

    answer : str = (await _ask("╰─❯ ")).strip().lower()

    return answer not in ("q", "quit", "exit", "chat")


async def _recordOnce(config : SpeechConfig):

    console.print(
        "\n[bold red]● Listening...[/bold red] [dim]speak now — stops after "
        f"{ config.silenceSeconds:g}s of silence, or press Enter / Ctrl+Alt+S[/dim]"
    )

    try:

        return await asyncio.to_thread(recordUtterance, config)

    except asyncio.CancelledError:

        speechState.recordingStopEvent.set()

        raise


async def _transcribeOnce(audio, config : SpeechConfig) -> RawTranscript:

    with console.status("[cyan]Transcribing locally...[/cyan]", spinner = "dots"):

        return await asyncio.to_thread(transcribe, audio, config)


async def runSpeechMode() -> None:

    config : SpeechConfig = loadSpeechConfig()

    history : SpeechChatHistory = SpeechChatHistory()

    logger.info("Speech mode started.")

    console.print(
        "\n[bold green]● Speech Mode Ready[/bold green] "
        "[dim]— local speech recognition, nothing leaves this computer[/dim]"
    )

    # ---- Preflight (clear, actionable messages; no silent cloud fallback) ----
    missing : list[str] = _missingPythonPackages()

    if missing:

        console.print(
            f"[bold red]Speech mode needs: { ', '.join(missing) }[/bold red]\n"
            f"[dim]Install with:[/dim] pip install { ' '.join(missing) }\n"
            "[dim]Returning to chat mode.[/dim]\n"
        )

        return

    try:

        checkMicrophone()

    except AudioUnavailableError as exception:

        console.print(f"[bold red]{ exception }[/bold red]\n[dim]Returning to chat mode.[/dim]\n")

        return

    try:

        console.print(f"[dim]Loading local speech model '{ config.asrModel }'...[/dim]")

        await asyncio.to_thread(loadModel, config)

    except SpeechModelUnavailableError as exception:

        console.print(f"[bold red]{ exception }[/bold red]\n[dim]Returning to chat mode.[/dim]\n")

        return

    ttsAvailable : bool = config.ttsEnabled and isTextToSpeechAvailable()

    if config.ttsEnabled and not ttsAvailable:

        console.print(
            f"[yellow]No local text-to-speech engine found — replies will be text only. { installHint() }[/yellow]"
        )

    # ---- Main loop ----
    from source.chat.agentChat import runAgentTurn

    try:

        while True:

            audio = await _recordOnce(config)

            if audio is None:

                console.print("[yellow]I did not hear anything.[/yellow]")

                if not await _askContinue():

                    break

                continue

            raw : RawTranscript = await _transcribeOnce(audio, config)

            if not raw.text.strip():

                console.print("[yellow]No speech could be recognised in that recording.[/yellow]")

                if not await _askContinue():

                    break

                continue

            polished = polishTranscript(raw.text)

            logger.info(f"Speech raw transcript: { raw.text }")
            logger.info(f"Speech polished transcript: { polished.text }")

            decision : ConfirmationDecision = await confirmTranscript(raw = raw, polished = polished.text)

            if decision.action == "quit":

                break

            if decision.action == "retry":

                continue

            approvedText : str = decision.text

            logger.info(f"User approved { decision.source } transcript for the Agent.")

            # Existing Agent flow (also writes agent memory, exactly like chat mode)
            agentResponse : str = await runAgentTurn(userPrompt = approvedText)

            if agentResponse.strip():

                history.saveTurn(userText = approvedText, assistantText = agentResponse)

                if ttsAvailable:

                    try:

                        await asyncio.to_thread(speak, agentResponse, config)

                    except asyncio.CancelledError:

                        speechState.playbackStopEvent.set()

                        raise

            if not await _askContinue():

                break

    finally:

        speechState.recordingStopEvent.set()

        logger.info("Speech mode ended.")