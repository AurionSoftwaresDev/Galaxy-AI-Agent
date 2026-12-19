"""Offline Kokoro model loading and speech playback."""

from threading import Lock
from typing import Any

from source.config.ttsConfigurations import (
    TTS_KOKORO_LANGUAGE_CODES,
    TTS_KOKORO_MODEL_FILE,
    TTS_KOKORO_REPO_ID,
    TTS_KOKORO_VOICES,
)
from source.speech.core import speechState
from source.speech.tts.providers.audioPlayback import _audioPlay

KOKORO_VOICES = TTS_KOKORO_VOICES
KOKORO_LANGUAGE_CODES = TTS_KOKORO_LANGUAGE_CODES
_MODEL_LOCK : Lock = Lock()
_KOKORO_PIPELINES : dict[
    str,
    Any
] = {}
_KOKORO_MODEL : Any = None


def playKokoro(
    text : str,
    voice : str,
    audioPlayer = None,
) -> bool:

    if audioPlayer is None:

        audioPlayer = _audioPlay

    if voice not in KOKORO_VOICES:

        raise RuntimeError(
            "Choose an available Kokoro voice in the TTS panel.",
        )

    try:

        from huggingface_hub import try_to_load_from_cache
        from kokoro import KModel, KPipeline

    except ImportError as error:

        raise RuntimeError(
            "Kokoro or Hugging Face Hub is not installed. Follow the offline Kokoro setup guide.",
        ) from error

    modelPath = try_to_load_from_cache(
        TTS_KOKORO_REPO_ID,
        TTS_KOKORO_MODEL_FILE,
    )

    modelConfigPath = try_to_load_from_cache(
        TTS_KOKORO_REPO_ID,
        "config.json",
    )

    voicePath = try_to_load_from_cache(
        TTS_KOKORO_REPO_ID,
        f"voices/{voice}.pt",
    )

    if not all(isinstance(
        path,
        str,
    ) for path in (modelPath, modelConfigPath, voicePath)):

        raise RuntimeError(
            "Kokoro model files are not cached locally. Install/download the Kokoro-82M "
            "model and selected voice once, then retry. No model download was started automatically.",
        )

    langCode = KOKORO_LANGUAGE_CODES.get(
        voice[:2],
        "a",
    )

    global _KOKORO_MODEL

    with _MODEL_LOCK:

        pipeline = _KOKORO_PIPELINES.get(
            langCode,
        )

        if pipeline is None:

            if _KOKORO_MODEL is None:

                _KOKORO_MODEL = KModel(
                    repo_id = TTS_KOKORO_REPO_ID,
                    config = modelConfigPath,
                    model = modelPath,
                ).eval()

            pipeline = KPipeline(
                lang_code = langCode,
                repo_id = TTS_KOKORO_REPO_ID,
                model = _KOKORO_MODEL,
            )

            _KOKORO_PIPELINES[langCode] = pipeline

    speechState.playbackStopEvent.clear()

    speechState.setSpeaking(
        True,
    )

    try:

        for _, _, generated in pipeline(
            text,
            voice = voicePath,
        ):

            if speechState.playbackStopEvent.is_set():

                return True

            audio = generated.audio.detach().cpu().numpy()

            if not audioPlayer(
                audio,
                24000,
            ):

                return False

        return True

    finally:

        speechState.setSpeaking(
            False,
        )

        speechState.playbackStopEvent.clear()