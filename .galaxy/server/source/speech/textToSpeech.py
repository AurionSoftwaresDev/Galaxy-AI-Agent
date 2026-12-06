"""
    Local text-to-speech using the operating system's built-in engine:

        Windows : System.Speech (SAPI) through PowerShell
        macOS   : `say`
        Linux   : `espeak-ng` / `espeak` / `spd-say`

    All are free and work offline; there is no cloud fallback. If none exists the
    reply is still shown as text and the user is told how to enable speech output.
"""

import platform
import re
import shutil
import subprocess
import time

from source.speech import speechState
from source.speech.speechConfig import SpeechConfig
from source.utils.logger import logger

_DEVANAGARI : re.Pattern = re.compile(r"[\u0900-\u097F]")

_WINDOWS_SCRIPT : str = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$lang = $env:SPEECH_TTS_LANG
$voice = $synth.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like "$lang*" } | Select-Object -First 1
if ($voice) { $synth.SelectVoice($voice.VoiceInfo.Name) }
$synth.Speak([Console]::In.ReadToEnd())
"""


def cleanTextForSpeech(text : str, maxChars : int) -> str:

    """ Strips markdown / code so the spoken version sounds natural. """

    spoken : str = re.sub(r"```.*?```", " (code block omitted) ", text, flags = re.DOTALL)
    spoken = re.sub(r"`([^`]*)`", r"\1", spoken)
    spoken = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", spoken)
    spoken = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", spoken)
    spoken = re.sub(r"https?://\S+", " link ", spoken)
    spoken = re.sub(r"^\s{0,3}#{1,6}\s*", "", spoken, flags = re.MULTILINE)
    spoken = re.sub(r"^\s*[-*+]\s+", "", spoken, flags = re.MULTILINE)
    spoken = re.sub(r"^\s*\d+[.)]\s+", "", spoken, flags = re.MULTILINE)
    spoken = re.sub(r"[*_~>|]+", " ", spoken)
    spoken = re.sub(r"\s+", " ", spoken).strip()

    if len(spoken) > maxChars:

        cut : str = spoken[:maxChars]

        lastStop : int = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "), cut.rfind("\u0964 "))

        spoken = (cut[:lastStop + 1] if lastStop > maxChars // 2 else cut).strip()

        spoken += " ... The rest is shown on screen."

    return spoken


def detectSpeechLanguage(text : str) -> str:

    return "hi" if _DEVANAGARI.search(text) else "en"


def _buildCommand(language : str) -> tuple[str, list[str], dict[str, str]] | None:

    """ Returns (backend name, command, extra environment) or None. Text goes to stdin. """

    system : str = platform.system()

    if system == "Darwin" and shutil.which("say"):

        command : list[str] = ["say"]

        if language == "hi":

            command += ["-v", "Lekha"]

        return "macOS say", command, {}

    if system == "Windows":

        powershell : str | None = shutil.which("powershell") or shutil.which("pwsh")

        if powershell:

            return (
                "Windows System.Speech",
                [powershell, "-NoProfile", "-NonInteractive", "-Command", _WINDOWS_SCRIPT],
                {"SPEECH_TTS_LANG": language},
            )

    for binary in ("espeak-ng", "espeak"):

        if shutil.which(binary):

            return binary, [binary, "-v", language, "--stdin"], {}

    if shutil.which("spd-say"):

        return "speech-dispatcher", ["spd-say", "-w", "-e"], {}

    return None


def isTextToSpeechAvailable() -> bool:

    return _buildCommand("en") is not None


def installHint() -> str:

    system : str = platform.system()

    if system == "Linux":

        return "Install a free local voice: sudo apt install espeak-ng"

    if system == "Windows":

        return "PowerShell with System.Speech is required (built in to Windows)."

    return "macOS `say` was not found."


def speak(text : str, config : SpeechConfig) -> bool:

    """
        Blocking. Speaks `text` with the local engine. Returns True when speech
        finished or was stopped by the user, False if no engine is available or it failed.
    """

    spoken : str = cleanTextForSpeech(text, config.ttsMaxChars)

    if not spoken:

        return True

    built = _buildCommand(detectSpeechLanguage(spoken))

    if built is None:

        return False

    backend, command, extraEnvironment = built

    import os

    environment : dict[str, str] = {**os.environ, **extraEnvironment}

    speechState.playbackStopEvent.clear()
    speechState.setSpeaking(True)

    try:

        logger.info(f"Speaking reply with local engine: { backend }")

        process = subprocess.Popen(
            command,
            stdin = subprocess.PIPE,
            stdout = subprocess.DEVNULL,
            stderr = subprocess.DEVNULL,
            env = environment,
        )

        try:

            assert process.stdin is not None

            process.stdin.write(spoken.encode("utf-8"))
            process.stdin.close()

        except (BrokenPipeError, OSError):

            pass

        while process.poll() is None:

            if speechState.playbackStopEvent.is_set():

                process.terminate()

                try:

                    process.wait(timeout = 2)

                except subprocess.TimeoutExpired:

                    process.kill()

                return True

            time.sleep(0.1)

        return process.returncode == 0

    except Exception as exception:

        logger.warning(f"Local text-to-speech failed: { exception }")

        return False

    finally:

        speechState.setSpeaking(False)

        speechState.playbackStopEvent.clear()
