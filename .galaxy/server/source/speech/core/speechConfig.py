"""
    Speech mode configuration.

    Every value can be overridden with an environment variable (or the project's
    .env file). Nothing here points at a paid or cloud speech service.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from source.config.databasePaths import DATABASES_ROOT_PATH


def _envBool(name : str, default : bool) -> bool:

    value : str | None = os.getenv(name)

    if value is None:

        return default

    return value.strip().lower() in ("1", "true", "yes", "on")


def _envFloat(name : str, default : float) -> float:

    try:

        return float(os.getenv(name, default))

    except ValueError:

        return default


def _envInt(name : str, default : int) -> int:

    try:

        return int(os.getenv(name, default))

    except ValueError:

        return default


@dataclass(frozen = True)
class SpeechConfig:

    # ASR (faster-whisper, runs fully on this machine)
    asrModel            : str   = "small"       # tiny | base | small | medium | large-v3 | or a local folder path
    asrDevice           : str   = "auto"        # auto | cpu | cuda
    asrComputeType      : str   = "default"     # default => int8 on CPU, float16 on CUDA
    modelDirectory      : Path  = DATABASES_ROOT_PATH / "speech_models"
    allowModelDownload  : bool  = False         # one-time free model download needs consent
    hinglishPrimer      : bool  = True          # bias Whisper toward Roman-script Hinglish
    romanizeHindi       : bool  = False         # optional: Devanagari -> Roman (needs indic-transliteration)

    # Recording
    sampleRate          : int   = 16000
    silenceSeconds      : float = 2.0           # auto-stop after this much silence once speech was heard
    noSpeechTimeout     : float = 10.0          # give up if nothing was said at all
    maxSeconds          : float = 120.0
    minSpeechSeconds    : float = 0.4

    # TTS (local only)
    ttsEnabled          : bool  = True
    ttsMaxChars         : int   = 1500


def loadSpeechConfig() -> SpeechConfig:

    defaults : SpeechConfig = SpeechConfig()

    return SpeechConfig(
        asrModel           = os.getenv("SPEECH_ASR_MODEL", defaults.asrModel).strip() or defaults.asrModel,
        asrDevice          = os.getenv("SPEECH_ASR_DEVICE", defaults.asrDevice).strip().lower(),
        asrComputeType     = os.getenv("SPEECH_ASR_COMPUTE_TYPE", defaults.asrComputeType).strip().lower(),
        modelDirectory     = Path(os.getenv("SPEECH_MODEL_DIR", str(defaults.modelDirectory))),
        allowModelDownload = _envBool("SPEECH_ALLOW_MODEL_DOWNLOAD", defaults.allowModelDownload),
        hinglishPrimer     = _envBool("SPEECH_HINGLISH_PRIMER", defaults.hinglishPrimer),
        romanizeHindi      = _envBool("SPEECH_ROMANIZE_HINDI", defaults.romanizeHindi),
        sampleRate         = _envInt("SPEECH_SAMPLE_RATE", defaults.sampleRate),
        silenceSeconds     = _envFloat("SPEECH_SILENCE_SECONDS", defaults.silenceSeconds),
        noSpeechTimeout    = _envFloat("SPEECH_NO_SPEECH_TIMEOUT", defaults.noSpeechTimeout),
        maxSeconds         = _envFloat("SPEECH_MAX_SECONDS", defaults.maxSeconds),
        minSpeechSeconds   = _envFloat("SPEECH_MIN_SPEECH_SECONDS", defaults.minSpeechSeconds),
        ttsEnabled         = _envBool("SPEECH_TTS_ENABLED", defaults.ttsEnabled),
        ttsMaxChars        = _envInt("SPEECH_TTS_MAX_CHARS", defaults.ttsMaxChars),
    )
