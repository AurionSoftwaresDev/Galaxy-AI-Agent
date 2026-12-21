"""
    Tiny shared state so the global keyboard shortcuts (a different thread) can
    stop a recording or silence the spoken reply that speech mode is running.
"""

import threading

recordingStopEvent  : threading.Event = threading.Event()
playbackStopEvent   : threading.Event = threading.Event()

_lock               : threading.Lock  = threading.Lock()
_isRecording        : bool            = False
_isSpeaking         : bool            = False
_playbackAmplitude  : float           = 0.0
_playbackSpectrum   : tuple[float, ...] = ()


def setRecording(value : bool) -> None:

    global _isRecording

    with _lock:

        _isRecording = value


def setSpeaking(value : bool) -> None:

    global _isSpeaking
    global _playbackAmplitude
    global _playbackSpectrum

    with _lock:

        _isSpeaking = value
        if not value:

            _playbackAmplitude = 0.0
            _playbackSpectrum = ()


def setPlaybackMetrics(amplitude : float, spectrum : tuple[float, ...]) -> None:

    global _playbackAmplitude
    global _playbackSpectrum

    with _lock:

        _playbackAmplitude = max(0.0, min(float(amplitude), 1.0))
        _playbackSpectrum = tuple(
            max(0.0, min(float(value), 1.0)) for value in spectrum
        )


def getPlaybackMetrics() -> dict[str, object]:

    with _lock:

        return {
            "speaking" : _isSpeaking,
            "amplitude" : _playbackAmplitude,
            "spectrum" : list(_playbackSpectrum),
        }


def isRecording() -> bool:

    with _lock:

        return _isRecording


def isSpeaking() -> bool:

    with _lock:

        return _isSpeaking


def requestStop() -> bool:

    """
        Called from the keyboard shortcut thread.

        Stops the active recording and/or the spoken reply.
        Returns True when something was actually running.
    """

    stoppedSomething : bool = False

    if isRecording():

        recordingStopEvent.set()

        stoppedSomething = True

    if isSpeaking():

        playbackStopEvent.set()

        stoppedSomething = True

    return stoppedSomething
