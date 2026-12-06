"""
    Microphone capture (sounddevice / PortAudio) with simple energy-based
    end-of-speech detection. Fully local - no network involved.

    Recording stops when ANY of these happens:
        * the stop shortcut is pressed (Ctrl/Cmd+Alt+S, or the speech shortcut again)
        * Enter is pressed in the terminal
        * silence lasts `silenceSeconds` after speech was heard
        * `maxSeconds` is reached
"""

import os
import queue
import sys
import time

from source.speech import speechState
from source.speech.speechConfig import SpeechConfig
from source.utils.logger import logger


class AudioUnavailableError(RuntimeError):

    pass


def _enterPressed() -> bool:

    """ Non-blocking check for the Enter key (no stray stdin reader threads). """

    try:

        if not sys.stdin or not sys.stdin.isatty():

            return False

        if os.name == "nt":

            import msvcrt

            while msvcrt.kbhit():

                if msvcrt.getwch() in ("\r", "\n"):

                    return True

            return False

        import select

        readable, _, _ = select.select([sys.stdin], [], [], 0)

        if readable:

            sys.stdin.readline()

            return True

    except Exception:

        return False

    return False


def checkMicrophone() -> None:

    try:

        import sounddevice

    except Exception as exception:

        raise AudioUnavailableError(
            f"sounddevice / PortAudio is not available ({ exception }). "
            "Install it with: pip install sounddevice  "
            "(Linux also needs: sudo apt install libportaudio2)"
        ) from exception

    try:

        sounddevice.query_devices(kind = "input")

    except Exception as exception:

        raise AudioUnavailableError(
            f"No usable microphone / input device was found ({ exception })."
        ) from exception


def recordUtterance(config : SpeechConfig):

    """
        Blocks until the utterance ends. Returns a mono float32 numpy array at
        `config.sampleRate`, or None if nothing audible was captured.
    """

    import numpy
    import sounddevice

    checkMicrophone()

    speechState.recordingStopEvent.clear()

    audioQueue : queue.Queue = queue.Queue()

    def onAudio(indata, frames, timeInfo, status) -> None:

        if status:

            logger.debug(f"Audio stream status: { status }")

        audioQueue.put(indata.copy().reshape(-1))

    chunks          : list = []
    heardSpeech     : bool = False
    speechSamples   : int  = 0
    lastVoiceAt     : float = 0.0
    noiseFloor      : float | None = None
    calibration     : list[float] = []
    startedAt       : float = time.monotonic()

    speechState.setRecording(True)

    try:

        with sounddevice.InputStream(
            samplerate = config.sampleRate,
            channels = 1,
            dtype = "float32",
            blocksize = int(config.sampleRate * 0.05),
            callback = onAudio,
        ):

            while True:

                now : float = time.monotonic()

                if speechState.recordingStopEvent.is_set() or _enterPressed():

                    break

                if now - startedAt >= config.maxSeconds:

                    break

                try:

                    block = audioQueue.get(timeout = 0.1)

                except queue.Empty:

                    continue

                chunks.append(block)

                level : float = float(numpy.sqrt(numpy.mean(numpy.square(block)) + 1e-12))

                # First ~0.4s calibrates ambient noise
                if noiseFloor is None:

                    calibration.append(level)

                    if len(calibration) >= 8:

                        noiseFloor = max(float(numpy.median(calibration)), 0.002)

                    continue

                isVoice : bool = level > max(noiseFloor * 3.0, 0.012)

                if isVoice:

                    heardSpeech = True
                    lastVoiceAt = now
                    speechSamples += len(block)

                if heardSpeech and now - lastVoiceAt >= config.silenceSeconds:

                    break

                if not heardSpeech and now - startedAt >= config.noSpeechTimeout:

                    break

    finally:

        speechState.setRecording(False)

        speechState.recordingStopEvent.clear()

    if not chunks:

        return None

    audio = numpy.concatenate(chunks).astype("float32")

    # An explicit manual stop never has "heardSpeech" gating - the user decided.
    if speechSamples / config.sampleRate < config.minSpeechSeconds and not heardSpeech:

        # Still return audio if it is non-trivial; Whisper's VAD filters silence.
        if float(numpy.max(numpy.abs(audio))) < 0.02:

            return None

    return audio
