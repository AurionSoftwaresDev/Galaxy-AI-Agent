"""
    Local speech-to-text using faster-whisper (CTranslate2 build of OpenAI's
    open-source Whisper). Free, runs on CPU or NVIDIA GPU, works offline once the
    model files are on disk, and supports automatic detection, Hinglish-focused
    detection, or a user-selected language.

    The RAW transcript produced here is never modified; polishing happens in
    transcriptPolisher.py and the two are kept separate.
"""

import re
import threading
from dataclasses import dataclass

from rich.console import Console
from source.speech.core.speechConfig import SpeechConfig

from source.utils.logger import logger

console : Console = Console()

# Balanced Hindi-English examples. Whisper uses this as context, so keep both
# languages represented and ask it to transcribe the speaker's actual words
# instead of translating or preferring Roman-script Hinglish.
_HINGLISH_PRIMER : str = (
    "Transcribe the speaker's Hindi and English words exactly. Write Hindi in "
    "Roman script and keep English words in English. Do not translate. Example: "
    "mujhe weather batao. Please check the weather."
)

_DEVANAGARI : re.Pattern = re.compile(r"[\u0900-\u097F]")


class SpeechModelUnavailableError(RuntimeError):

    pass


@dataclass
class RawTranscript:

    text                : str
    language            : str | None
    languageProbability : float
    durationSeconds     : float


_model                  = None
_modelKey               : tuple | None = None
_modelLock              : threading.Lock = threading.Lock()


def _resolveDevice(config : SpeechConfig) -> tuple[str, str]:

    device : str = config.asrDevice

    if device == "auto":

        try:

            import ctranslate2

            device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"

        except Exception:

            device = "cpu"

    computeType : str = config.asrComputeType

    if computeType == "default":

        computeType = "float16" if device == "cuda" else "int8"

    return device, computeType


def _askToDownload(config : SpeechConfig) -> bool:

    if config.allowModelDownload:

        return True

    import sys

    if not sys.stdin or not sys.stdin.isatty():

        return False

    console.print(
        f"\n[bold yellow]Speech model '{ config.asrModel }' is not on this computer yet.[/bold yellow]\n"
        f"[dim]It is a free open-source model; downloading it is a ONE-TIME step and nothing\n"
        f"is sent anywhere afterwards - transcription then runs fully offline.\n"
        f"It will be stored in: { config.modelDirectory }[/dim]"
    )

    try:

        answer : str = input("Download it now? [y/N]: ").strip().lower()

    except (EOFError, KeyboardInterrupt):

        return False

    return answer in ("y", "yes")


def loadModel(config : SpeechConfig):

    """ Loads (and caches) the faster-whisper model. Offline first. """

    global _model, _modelKey

    try:

        from faster_whisper import WhisperModel

    except Exception as exception:

        raise SpeechModelUnavailableError(
            f"faster-whisper is not installed ({ exception }). "
            "Install it with: pip install faster-whisper"
        ) from exception

    device, computeType = _resolveDevice(config)

    key : tuple = (config.asrModel, device, computeType, str(config.modelDirectory))

    with _modelLock:

        if _model is not None and _modelKey == key:

            return _model

        config.modelDirectory.mkdir(parents = True, exist_ok = True)

        def build(localOnly : bool) -> WhisperModel:

            return WhisperModel(
                config.asrModel,
                device = device,
                compute_type = computeType,
                download_root = str(config.modelDirectory),
                local_files_only = localOnly,
            )

        logger.info(f"Loading local ASR model '{ config.asrModel }' on { device } ({ computeType })")

        try:

            _model = build(localOnly = True)

        except Exception as offlineError:

            logger.info(f"ASR model not available offline: { offlineError }")

            if not _askToDownload(config):

                raise SpeechModelUnavailableError(
                    f"The speech model '{ config.asrModel }' is not available offline and "
                    "no download was approved, so speech mode will not use any network.\n"
                    "Options: set SPEECH_ALLOW_MODEL_DOWNLOAD=1 for a one-time free download, or copy a "
                    "faster-whisper model folder to your machine and set SPEECH_ASR_MODEL to its path."
                ) from offlineError

            try:

                _model = build(localOnly = False)

            except Exception as downloadError:

                raise SpeechModelUnavailableError(
                    f"Could not download or load the speech model: { downloadError }"
                ) from downloadError

        _modelKey = key

        return _model


def _romanize(text : str) -> str:

    """ Optional Devanagari -> Roman (Hinglish style). Pure-Python, offline. """

    if not _DEVANAGARI.search(text):

        return text

    try:

        from indic_transliteration import sanscript

        return sanscript.transliterate(text, sanscript.DEVANAGARI, sanscript.ITRANS).lower()

    except Exception:

        logger.warning("SPEECH_ROMANIZE_HINDI is on but indic-transliteration is not installed.")

        return text


def transcribe(
    audio,
    config : SpeechConfig,
    languagePreference : str = "hinglish",
) -> RawTranscript:

    """
        `audio` is a mono float32 numpy array at config.sampleRate.
        Language is auto-detected; the task is always "transcribe" (never translate).
    """

    model = loadModel(config)

    preference = languagePreference.strip().casefold()
    language = None if preference in ("auto", "hinglish") else preference
    initialPrompt = (
        _HINGLISH_PRIMER if preference == "hinglish"
        else None
    )

    segments, info = model.transcribe(
        audio,
        language = language,                           # auto/Hinglish or selected language
        task = "transcribe",
        beam_size = 5,
        vad_filter = True,                             # drops silence, avoids hallucinated text
        condition_on_previous_text = False,
        initial_prompt = initialPrompt if config.hinglishPrimer else None,
    )

    text : str = " ".join(segment.text.strip() for segment in segments).strip()

    # Whisper sometimes parrots the primer when there is no real speech.
    if config.hinglishPrimer and text and text.strip() in (
        _HINGLISH_PRIMER,
        _HINGLISH_PRIMER.strip("."),
    ):

        text = ""

    if config.romanizeHindi:

        text = _romanize(text)

    logger.info(
        f"ASR done: language={ info.language } "
        f"probability={info.language_probability:.2f} "
        f"duration={ info.duration:.1f}s"
    )

    return RawTranscript(
        text = text,
        language = info.language,
        languageProbability = float(info.language_probability),
        durationSeconds = float(info.duration),
    )
