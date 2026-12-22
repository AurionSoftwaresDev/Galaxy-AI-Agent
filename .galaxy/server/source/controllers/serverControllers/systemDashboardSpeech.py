"""Local desktop speech recognition, synthesis, and TTS settings endpoints."""

import asyncio
import io
import os
import wave

from dotenv import set_key
from fastapi import HTTPException, Request

from source.config.toolConfigurations.systemDashboardConfig import (
    SYSTEM_DASHBOARD_ALLOWED_CLIENTS,
    SYSTEM_DASHBOARD_ENV_FILE,
    SYSTEM_DASHBOARD_SPEECH_MAX_BYTES,
    SYSTEM_DASHBOARD_SPEECH_MAX_SECONDS,
)
from source.models.serverModels.systemDashboardModels import (
    SpeechLanguageUpdate,
    SpeechSynthesisRequest,
    TTSCredentialUpdate,
    TTSSettingsUpdate,
)
from source.utils.logger import logger


def _require_local_client(
    request : Request,
) -> None:
    
    host = request.client.host if request.client else ""
    
    if host not in SYSTEM_DASHBOARD_ALLOWED_CLIENTS:
        
        raise HTTPException(
            status_code = 403,
            detail = "Desktop dashboard is available only locally.",
        )


async def transcribe_speech_audio(
    request : Request,
    language : str | None = None,
) -> dict:
    
    """Transcribe a short WAV recording locally for the desktop voice UI."""

    _require_local_client(
        request,
    )

    chunks : list[bytes] = []

    size = 0

    async for chunk in request.stream():

        size += len(
            chunk,
        )

        if size > SYSTEM_DASHBOARD_SPEECH_MAX_BYTES:

            raise HTTPException(
                status_code = 413,
                detail = "Voice recording is too large.",
            )

        chunks.append(
            chunk,
        )

    if not chunks:

        raise HTTPException(
            status_code = 400,
            detail = "Voice recording is empty.",
        )

    config = None

    try:

        from source.speech.asr.speechLanguages import (
            getSpeechLanguagePreference,
            isSupportedSpeechLanguage,
        )
        
        from source.speech.asr.transcriber import transcribe
        
        from source.speech.core.speechConfig import loadSpeechConfig

        config = loadSpeechConfig()

        selectedLanguage = language or getSpeechLanguagePreference()

        if not isSupportedSpeechLanguage(
            selectedLanguage,
        ):

            raise HTTPException(
                status_code = 422,
                detail = "Selected speech language is not supported.",
            )

        with wave.open(
            io.BytesIO(
                b"".join(
                    chunks,
                ),
            ),
            "rb",
        ) as recording:

            if (
                recording.getnchannels() != 1 or
                recording.getsampwidth() != 2 or
                recording.getcomptype() != "NONE"
            ):

                raise HTTPException(
                    status_code = 415,
                    detail = "Voice recording must be mono, 16-bit PCM WAV.",
                )

            if recording.getframerate() != config.sampleRate:

                raise HTTPException(
                    status_code = 415,
                    detail = f"Voice recording must use a {config.sampleRate} Hz sample rate.",
                )

            frame_count = recording.getnframes()

            duration = frame_count / max(
                recording.getframerate(),
                1,
            )

            if duration <= 0 or duration > SYSTEM_DASHBOARD_SPEECH_MAX_SECONDS:

                raise HTTPException(
                    status_code = 413,
                    detail = f"Voice recording must be shorter than {SYSTEM_DASHBOARD_SPEECH_MAX_SECONDS} seconds.",
                )

            pcm = recording.readframes(
                frame_count,
            )

        import numpy

        audio = numpy.frombuffer(
            pcm,
            dtype = "<i2",
        ).astype(
            "float32",
        ) / 32768.0

        from source.speech.asr.transcriber import SpeechModelUnavailableError

        try:

            transcript = await asyncio.to_thread(
                transcribe,
                audio,
                config,
                selectedLanguage,
            )

        except SpeechModelUnavailableError as error:

            raise HTTPException(
                status_code = 503,
                detail = str(
                    error,
                ),
            ) from error

        return {
            "text" : transcript.text,
            "language" : transcript.language,
            "language_preference" : selectedLanguage,
            "language_probability" : transcript.languageProbability,
            "duration_seconds" : transcript.durationSeconds,
        }

    except HTTPException:

        raise

    except (wave.Error, EOFError, ValueError) as error:

        raise HTTPException(
            status_code = 400,
            detail = "Could not read the WAV voice recording.",
        ) from error

    except Exception as error:

        logger.exception(
            "Local speech transcription failed: %s",
            error,
        )

        raise HTTPException(
            status_code = 503,
            detail = "Local speech recognition is unavailable. Check the speech dependencies and model setup.",
        ) from error


def speech_language_preferences(
    request : Request,
) -> dict:
    
    """Return the saved language mode and languages supported by local Whisper."""

    _require_local_client(
        request,
    )

    from source.speech.asr.speechLanguages import (
        getSpeechLanguagePreference,
        speechLanguageOptions,
    )

    return {
        "language" : getSpeechLanguagePreference(),
        "languages" : speechLanguageOptions(),
        "default" : "hinglish",
    }


def update_speech_language(
    request : Request,
    payload : SpeechLanguageUpdate,
) -> dict:
    
    """Persist the desktop's local speech language selection."""

    _require_local_client(
        request,
    )

    from source.speech.asr.speechLanguages import (
        isSupportedSpeechLanguage,
        saveSpeechLanguagePreference,
        speechLanguageOptions,
    )

    if not isSupportedSpeechLanguage(
        payload.language,
    ):

        raise HTTPException(
            status_code = 422,
            detail = "Selected speech language is not supported.",
        )

    language = saveSpeechLanguagePreference(
        payload.language,
    )

    return {
        "success" : True,
        "language" : language,
        "languages" : speechLanguageOptions(),
    }


async def speak_speech_response(
    request : Request,
    payload : SpeechSynthesisRequest,
) -> dict:
    
    """Play an agent response through the selected provider and local fallbacks."""

    _require_local_client(
        request,
    )

    from source.speech.core.speechConfig import loadSpeechConfig
    
    from source.speech.tts.ttsProviders import speak

    config = loadSpeechConfig()

    if not config.ttsEnabled:

        raise HTTPException(
            status_code = 503,
            detail = "Text-to-speech is disabled by SPEECH_TTS_ENABLED.",
        )

    try:

        result = await asyncio.to_thread(
            speak,
            payload.text,
            config,
        )

        if not result.success:

            raise HTTPException(
                status_code = 503,
                detail = result.message,
            )

        return {
            "success" : True,
            "provider" : result.provider,
            "fallback" : result.fallback,
            "message" : result.message,
        }

    except HTTPException:

        raise

    except Exception as error:

        logger.exception(
            "Local desktop speech output failed: %s",
            error,
        )

        raise HTTPException(
            status_code = 500,
            detail = "Could not play the agent response through the selected speech provider.",
        ) from error


def tts_status(
    request : Request,
) -> dict:
    
    """Read provider readiness, selection, monthly usage and configured limits."""

    _require_local_client(
        request,
    )

    from source.speech.core.speechConfig import loadSpeechConfig
    
    from source.speech.tts.ttsProviders import getStatus

    return getStatus(
        loadSpeechConfig(),
    )


def update_tts_settings(
    request : Request,
    payload : TTSSettingsUpdate,
) -> dict:
    
    """Save the user's independent TTS provider and usage-limit settings."""

    _require_local_client(
        request,
    )

    from source.speech.tts.ttsProviders import updateSettings

    try:

        return updateSettings(
            payload.model_dump(
                exclude_unset = True,
                exclude_none = True,
            ),
        )

    except (ValueError, TypeError) as error:

        raise HTTPException(
            status_code = 422,
            detail = str(
                error,
            ),
        ) from error


def update_tts_credential(
    request : Request,
    payload : TTSCredentialUpdate,
) -> dict:
    
    """Store an ElevenLabs key without returning or logging its value."""

    _require_local_client(
        request,
    )

    value = payload.elevenlabs_api_key.strip()

    if not value or "\n" in value or "\r" in value:

        raise HTTPException(
            status_code = 422,
            detail = "Enter a valid ElevenLabs API key.",
        )

    SYSTEM_DASHBOARD_ENV_FILE.parent.mkdir(
        parents = True,
        exist_ok = True,
    )

    set_key(
        str(
            SYSTEM_DASHBOARD_ENV_FILE,
        ),
        "ELEVENLABS_API_KEY",
        value,
        quote_mode = "always",
    )

    os.environ["ELEVENLABS_API_KEY"] = value

    from source.speech.tts.ttsProviders import invalidateProviderStatusCache

    invalidateProviderStatusCache()

    return {
        "success" : True,
        "configured" : True,
        "name" : "ELEVENLABS_API_KEY",
    }


def stop_speech_response(
    request : Request,
) -> dict:
    
    """Request cancellation of the active local TTS playback process."""

    _require_local_client(
        request,
    )

    from source.speech.tts.ttsProviders import stopPlayback

    return {
        "success" : True,
        "was_speaking" : stopPlayback(),
    }


def speech_playback_activity(
    request : Request,
) -> dict:
    
    """Expose local playback level and spectrum for the desktop voice visualizer."""

    _require_local_client(
        request,
    )

    from source.speech.core.speechState import getPlaybackMetrics

    return getPlaybackMetrics()
