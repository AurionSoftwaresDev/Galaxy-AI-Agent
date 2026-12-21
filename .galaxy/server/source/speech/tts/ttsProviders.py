"""Compatibility facade for the independent TTS provider runtime.

Provider adapters, readiness probes, and persistence live in focused modules;
existing backend routes continue importing this stable entry point.
"""

import importlib  # noqa: F401 - kept as a stable test/patch seam
import subprocess  # noqa: F401 - kept as a stable test/patch seam
import time
from pathlib import Path
from threading import Lock
from typing import Any

import httpx  # noqa: F401 - kept as a stable test/patch seam
import numpy

from source.config.databasePaths import TTS_PREFERENCES_PATH, TTS_USAGE_PATH
from source.config.ttsConfigurations import (
    TTS_ELEVENLABS_MODELS,
    TTS_KOKORO_LANGUAGE_CODES,
    TTS_KOKORO_VOICES,
    TTS_OLLAMA_MAX_CHARS,
    TTS_PREFERENCES_DEFAULTS,
)
from source.models.serverModels.Speech.ttsProviderModels import ProviderResult
from source.speech.core import speechState
from source.speech.core.speechConfig import SpeechConfig
from source.speech.tts import providerState
from source.speech.tts.providerErrors import ElevenLabsRequestError
from source.speech.tts.providers import (
    audioPlayback,
    elevenLabsProvider,
    kokoroProvider,
    ollamaPhononProvider,
    systemVoiceProvider,
)
from source.speech.tts.providerStatus import (
    _providerAvailability as _checkProviderAvailability,
)
from source.speech.tts.textToSpeech import cleanTextForSpeech
from source.utils.logger import logger

PREFERENCE_PATH : Path = TTS_PREFERENCES_PATH
USAGE_PATH : Path = TTS_USAGE_PATH
_STATE_LOCK : Lock = providerState._STATE_LOCK
_STATUS_CACHE : tuple[
    float,
    list[dict[
        str,
        Any
    ]]
] | None = None
_STATUS_CACHE_LOCK : Lock = Lock()
DEFAULT_PREFERENCES = TTS_PREFERENCES_DEFAULTS
KOKORO_VOICES = TTS_KOKORO_VOICES
KOKORO_LANGUAGE_CODES = TTS_KOKORO_LANGUAGE_CODES
ELEVENLABS_MODELS = TTS_ELEVENLABS_MODELS


def _readJson(
    path : Path,
    fallback : dict[
        str,
        Any
    ],
) -> dict[
    str,
    Any
]:

    return providerState._readJson(
        path,
        fallback,
    )


def _writeJson(
    path : Path,
    value : dict[
        str,
        Any
    ],
) -> None:

    providerState._writeJson(
        path,
        value,
    )


def getPreferences() -> dict[
    str,
    Any
]:

    return providerState.getPreferences()


def savePreferences(
    updates : dict[
        str,
        Any
    ],
) -> dict[
    str,
    Any
]:

    result = providerState.savePreferences(
        updates,
    )

    invalidateProviderStatusCache()

    return result


def _usageMonth() -> str:

    return providerState._usageMonth()


def _usageData() -> dict[
    str,
    Any
]:

    return providerState._usageData(
        USAGE_PATH,
    )


def _estimateElevenCost(
    characters : int,
    model : str,
) -> float:

    return providerState._estimateElevenCost(
        characters,
        model,
    )


def _audioPlay(
    samples : numpy.ndarray,
    sampleRate : int,
) -> bool:

    return audioPlayback._audioPlay(
        samples,
        sampleRate,
    )


def _playWavBytes(
    data : bytes,
) -> bool:

    return audioPlayback._playWavBytes(
        data,
    )


def _playKokoro(
    text : str,
    voice : str,
) -> bool:

    return kokoroProvider.playKokoro(
        text,
        voice,
        audioPlayer = _audioPlay,
    )


def _playElevenLabs(
    text : str,
    preferences : dict[
        str,
        Any
    ],
) -> bool:

    return elevenLabsProvider.playElevenLabs(
        text,
        preferences,
        audioPlayer = _audioPlay,
    )


def _playOllama(
    text : str,
    preferences : dict[
        str,
        Any
    ],
) -> bool:

    return ollamaPhononProvider.playOllamaPhonon(
        text,
        preferences,
        wavPlayer = _playWavBytes,
    )


def _playSystem(
    text : str,
    config : SpeechConfig,
) -> bool:

    return systemVoiceProvider.playSystemVoice(
        text,
        config,
    )


def _providerAvailability(
    preferences : dict[
        str,
        Any
    ],
) -> list[dict[
    str,
    Any
]]:

    return _checkProviderAvailability(
        preferences,
    )


def _recordUsage(
    provider : str,
    characters : int,
    estimatedCost : float = 0.0,
) -> None:

    providerState._recordUsage(
        provider,
        characters,
        estimatedCost,
        path = USAGE_PATH,
    )


def _reserveElevenUsage(
    characters : int,
    model : str,
    characterCap : int,
    spendCap : float,
) -> bool:

    return providerState._reserveElevenUsage(
        characters,
        model,
        characterCap,
        spendCap,
        path = USAGE_PATH,
    )


def _releaseElevenUsage(
    characters : int,
    model : str,
) -> None:

    providerState._releaseElevenUsage(
        characters,
        model,
        path = USAGE_PATH,
    )


def _status(
    preferences : dict[
        str,
        Any
    ],
    config : SpeechConfig,
) -> dict[
    str,
    Any
]:

    usage = _usageData()

    providers = _providerAvailability(
        preferences,
    )

    tier = preferences["tier"]

    cloudCap = 0 if tier == "free" else int(
        preferences["premium_monthly_characters"],
    )

    elevenCharacters = int(
        usage["characters"].get(
            "elevenlabs",
            0,
        ),
    )

    spend = float(
        usage.get(
            "estimated_spend_usd",
            0.0,
        ),
    )

    spendCap = (
        0.0
        if tier == "free" else float(
            preferences["premium_monthly_spend_usd"],
        )
    )

    localCharacters = sum(
        int(
        usage["characters"].get(
            providerId,
            0,
        ),
    ) for providerId in ("kokoro", "ollama_phonon", "system"))

    localCap = int(
        preferences["free_monthly_characters"]
        if tier == "free" else preferences["premium_monthly_local_characters"],
    )

    for provider in providers:

        used = int(
            usage["characters"].get(
                provider["id"],
                0,
            ),
        )

        provider["monthly_characters_used"] = used

        provider["monthly_characters_limit"] = (
            cloudCap
            if provider["id"] == "elevenlabs" else None
        )

        provider["monthly_usage_characters"] = (
            used
            if provider["id"] == "elevenlabs" else localCharacters
        )

        provider["monthly_usage_limit"] = (
            cloudCap
            if provider["id"] == "elevenlabs" else localCap
        )

        provider["limit_reached"] = (
            provider["id"] == "elevenlabs" and
            (
                tier == "free" or
                cloudCap <= used or
                (
                    spendCap > 0 and
                    spend >= spendCap
                )
            )
        ) or (
            provider["id"] in ("kokoro", "ollama_phonon") and
            localCharacters >= localCap
        )

        provider["is_current"] = provider["id"] == preferences["provider"]

    selected = next(
        (item for item in providers if item["id"] == preferences["provider"]),
        providers[-1],
    )

    return {
        "preferences" : preferences,
        "providers" : providers,
        "current_provider" : preferences["provider"],
        "current_provider_name" : selected["name"],
        "tier" : tier,
        "month" : usage["month"],
        "usage" : {
            "characters_by_provider" : usage["characters"],
            "free_monthly_character_limit" : int(
                preferences["free_monthly_characters"],
            ),
            "premium_monthly_character_limit" : int(
                preferences["premium_monthly_characters"],
            ),
            "premium_monthly_local_character_limit" : int(
                preferences["premium_monthly_local_characters"],
            ),
            "premium_monthly_spend_limit_usd" : float(
                preferences["premium_monthly_spend_usd"],
            ),
            "estimated_spend_usd" : round(
                spend,
                4,
            ),
            "elevenlabs_characters_remaining" : max(
                0,
                cloudCap - elevenCharacters,
            ),
            "elevenlabs_spend_remaining_usd" : round(
                max(
                    0.0,
                    spendCap - spend,
                ),
                4,
            ),
        },
        "fallback_order" : preferences["fallbacks"] + [
            "system",
        ],
        "max_characters_per_response" : int(
            preferences["tts_max_chars"],
        ),
    }


def getStatus(
    config : SpeechConfig,
) -> dict[
    str,
    Any
]:

    """Return current provider readiness, selection, and monthly usage."""

    return _status(
        getPreferences(),
        config,
    )


def _providerCall(
    provider : str,
    text : str,
    preferences : dict[
        str,
        Any
    ],
    config : SpeechConfig,
) -> bool:

    if provider == "kokoro":

        return _playKokoro(
            text,
            str(
                preferences["kokoro_voice"],
            ),
        )

    if provider == "elevenlabs":

        return _playElevenLabs(
            text,
            preferences,
        )

    if provider == "ollama_phonon":

        if len(
            text,
        ) > TTS_OLLAMA_MAX_CHARS:

            raise RuntimeError(
                f"Ollama Phonon accepts up to {TTS_OLLAMA_MAX_CHARS:,} characters per request.",
            )

        return _playOllama(
            text,
            preferences,
        )

    if provider == "system":

        return _playSystem(
            text,
            config,
        )

    raise RuntimeError(
        "Unknown TTS provider.",
    )


def speak(
    text : str,
    config : SpeechConfig,
) -> ProviderResult:

    preferences = getPreferences()

    spoken = cleanTextForSpeech(
        text,
        int(
            preferences["tts_max_chars"],
        ),
    )

    if not spoken:

        return ProviderResult(
            True,
            preferences["provider"],
            "No speech content.",
        )

    tier = str(
        preferences["tier"],
    )

    usage = _usageData()

    cloudCap = 0 if tier == "free" else int(
        preferences["premium_monthly_characters"],
    )

    spendCap = (
        0.0
        if tier == "free" else float(
            preferences["premium_monthly_spend_usd"],
        )
    )

    provider = str(
        preferences["provider"],
    )

    ordered = [
        provider,
        *preferences["fallbacks"],
    ]

    if "system" not in ordered:

        ordered.append(
            "system",
        )

    failures : list[str] = []

    availability = _cachedProviderAvailability(
        preferences,
    )

    localCharacters = sum(
        int(
        usage["characters"].get(
            providerId,
            0,
        ),
    ) for providerId in ("kokoro", "ollama_phonon", "system"))

    localCap = int(
        preferences["free_monthly_characters"]
        if tier == "free" else preferences["premium_monthly_local_characters"],
    )

    for candidate in dict.fromkeys(
        ordered,
    ):

        elevenReservationMade = False

        if candidate == "elevenlabs":

            estimatedCost = _estimateElevenCost(
                len(
                    spoken,
                ),
                str(
                    preferences["elevenlabs_model"],
                ),
            )

            currentUsed = int(
                usage["characters"].get(
                    candidate,
                    0,
                ),
            )

            currentSpend = float(
                usage.get(
                    "estimated_spend_usd",
                    0.0,
                ),
            )

            if tier == "free":

                failures.append(
                    "ElevenLabs is disabled on the Free tier; select Premium to enable its capped usage.",
                )

                continue

            if not availability.get(
                candidate,
                {},
            ).get(
                "configured",
            ):

                failures.append(
                    availability.get(
                        candidate,
                        {},
                    ).get(
                        "message",
                        "ElevenLabs is not configured.",
                    ),
                )

                continue

            providerStatus = availability.get(
                candidate,
                {},
            )

            selectedVoice = str(
                preferences.get(
                    "elevenlabs_voice_id",
                    "",
                ),
            ).strip()

            selectedModel = str(
                preferences.get(
                    "elevenlabs_model",
                    "",
                ),
            ).strip()

            if not selectedVoice:

                failures.append(
                    "Select an ElevenLabs voice before using the provider.",
                )

                continue

            if providerStatus.get(
                "voices_verified",
            ) and selectedVoice not in {
                    str(
                voice.get(
                    "voice_id",
                    "",
                ),
            )
                    for voice in providerStatus.get(
                "voices",
                [],
            ) if isinstance(
                voice,
                dict,
            )
            }:

                failures.append(
                    "The selected ElevenLabs voice is no longer available; choose a voice from the refreshed list.",
                )

                continue

            if providerStatus.get(
                "models_verified",
            ) and selectedModel not in {
                    str(
                model.get(
                    "id",
                    "",
                ),
            )
                    for model in providerStatus.get(
                "models",
                [],
            ) if isinstance(
                model,
                dict,
            )
            }:

                failures.append(
                    "The selected ElevenLabs model is not enabled for this key; choose a supported model.",
                )

                continue

            if cloudCap <= 0 or currentUsed + len(
                spoken,
            ) > cloudCap:

                failures.append(
                    "ElevenLabs monthly character limit reached; using a local fallback.",
                )

                continue

            if spendCap <= 0 or currentSpend + estimatedCost > spendCap:

                failures.append(
                    "ElevenLabs monthly spending cap reached; using a local fallback.",
                )

                continue

            if not _reserveElevenUsage(
                len(
                    spoken,
                ),
                str(
                    preferences["elevenlabs_model"],
                ),
                cloudCap,
                spendCap,
            ):

                failures.append(
                    "ElevenLabs monthly cap was reached by another request; using a local fallback.",
                )

                continue

            elevenReservationMade = True

        elif (
            candidate in ("kokoro", "ollama_phonon") and
            localCharacters + len(
                spoken,
            ) > localCap
        ):

            failures.append(
                f"{candidate} monthly local usage limit reached; using the next fallback.",
            )

            continue

        elif (
            candidate == "system" and
            candidate == provider and
            localCharacters + len(
                spoken,
            ) > localCap
        ):

            failures.append(
                "System voice monthly local usage limit reached.",
            )

            continue

        elif candidate != "system" and not availability.get(
            candidate,
            {},
        ).get(
            "available",
        ):

            failures.append(
                availability.get(
                    candidate,
                    {},
                ).get(
                    "message",
                    f"{candidate} is unavailable.",
                ),
            )

            continue

        try:

            if _providerCall(
                candidate,
                spoken,
                preferences,
                config,
            ):

                if candidate != "elevenlabs":

                    _recordUsage(
                        candidate,
                        len(
                            spoken,
                        ),
                    )

                return ProviderResult(
                    True,
                    candidate,
                    (
                        "Speech completed."
                        if candidate == provider else f"Primary provider unavailable; used {candidate} fallback."
                    ),
                    fallback = candidate != provider,
                )

            failures.append(
                f"{candidate} could not play the generated speech.",
            )

        except Exception as error:

            if (
                candidate == "elevenlabs" and
                elevenReservationMade and
                isinstance(
                    error,
                    ElevenLabsRequestError,
                ) and
                error.rollbackReservation
            ):

                _releaseElevenUsage(
                    len(
                        spoken,
                    ),
                    str(
                        preferences["elevenlabs_model"],
                    ),
                )

            if isinstance(
                error,
                ElevenLabsRequestError,
            ) and error.responseDetail:

                logger.warning(
                    "TTS provider %s failed: %s ElevenLabs response: %s",
                    candidate,
                    error,
                    error.responseDetail,
                )

            else:

                logger.warning(
                    "TTS provider %s failed: %s",
                    candidate,
                    error,
                )

            failures.append(
                f"{candidate}: {error}",
            )

    return ProviderResult(
        False,
        provider,
        "Speech output failed. " + " ".join(
            failures[-4:],
        ),
    )


def _cachedProviderAvailability(
    preferences : dict[
        str,
        Any
    ],
) -> dict[
    str,
    dict[
        str,
        Any
    ]
]:

    global _STATUS_CACHE

    with _STATUS_CACHE_LOCK:

        cached = _STATUS_CACHE

    if cached is None or time.monotonic() - cached[0] > 20:

        providers = _providerAvailability(
            preferences,
        )

        cached = (time.monotonic(), providers)

        with _STATUS_CACHE_LOCK:

            _STATUS_CACHE = cached

    return {provider["id"]: provider for provider in cached[1]}


def speakWithProvider(
    text : str,
    config : SpeechConfig,
) -> ProviderResult:

    return speak(
        text,
        config,
    )


def invalidateProviderStatusCache() -> None:

    global _STATUS_CACHE

    with _STATUS_CACHE_LOCK:

        _STATUS_CACHE = None


def stopPlayback() -> bool:

    active = speechState.isSpeaking()

    speechState.playbackStopEvent.set()

    try:

        import sounddevice

        sounddevice.stop()

    except Exception:

        pass

    return active
