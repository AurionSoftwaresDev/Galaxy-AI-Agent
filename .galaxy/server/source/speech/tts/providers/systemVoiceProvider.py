"""Operating-system voice playback adapter."""

import os
import subprocess
import time

from source.speech.core import speechState
from source.speech.core.speechConfig import SpeechConfig
from source.speech.tts.textToSpeech import detectSpeechLanguage


def playSystemVoice(
    text : str,
    config : SpeechConfig,
) -> bool:

    from source.speech.tts.textToSpeech import _buildCommand

    built = _buildCommand(
        detectSpeechLanguage(
            text,
        ),
    )

    if built is None:

        raise RuntimeError(
            "System speech engine is unavailable.",
        )

    backend, command, extraEnvironment = built

    environment = {
        **os.environ,
        **extraEnvironment,
    }

    speechState.playbackStopEvent.clear()

    speechState.setSpeaking(
        True,
    )

    try:

        processArguments = command

        stdin = subprocess.PIPE

        if backend == "speech-dispatcher":

            # spd-say reads the utterance as an argument rather than stdin.
            processArguments = [
                *command,
                text,
            ]

            stdin = subprocess.DEVNULL

        process = subprocess.Popen(
            processArguments,
            stdin = stdin,
            stdout = subprocess.DEVNULL,
            stderr = subprocess.DEVNULL,
            env = environment,
        )

        if process.stdin is not None:

            process.stdin.write(
                text.encode(
                    "utf-8",
                ),
            )

            process.stdin.close()

        while process.poll() is None:

            if speechState.playbackStopEvent.is_set():

                process.terminate()

                try:

                    process.wait(
                        timeout = 2,
                    )

                except subprocess.TimeoutExpired:

                    process.kill()

                return True

            time.sleep(
                0.1,
            )

        if process.returncode != 0:

            raise RuntimeError(
                f"{ backend } exited with code { process.returncode }.",
            )

        return True

    finally:

        speechState.setSpeaking(
            False,
        )

        speechState.playbackStopEvent.clear()
