"""Read-only readiness probes for local and hosted TTS providers."""

import importlib
import os
from typing import Any

import httpx

from source.config.ttsConfigurations import (
    TTS_ELEVENLABS_BASE_URL,
    TTS_ELEVENLABS_KEY_URL,
    TTS_ELEVENLABS_PRICING_URL,
    TTS_KOKORO_MODEL_FILE,
    TTS_KOKORO_REPO_ID,
    TTS_KOKORO_SETUP_URL,
    TTS_KOKORO_VOICES,
    TTS_OLLAMA_PHONON_MODEL_URL,
    TTS_OLLAMA_SPEECH_GUIDE_URL,
    TTS_PROVIDER_STATUS_TIMEOUT_SECONDS,
)
from source.speech.tts.providerState import DEFAULT_PREFERENCES, ELEVENLABS_MODELS
from source.speech.tts.textToSpeech import _buildCommand
from source.utils.logger import logger


def _providerAvailability(
    preferences : dict[
        str,
        Any
    ],
) -> list[dict[
    str,
    Any
]]:

    providers : list[dict[
        str,
        Any
    ]] = []

    try:

        kokoroInstalled = importlib.util.find_spec(
            "kokoro",
        ) is not None

        if not kokoroInstalled:

            raise ImportError

        from huggingface_hub import try_to_load_from_cache

        modelPaths = (
            try_to_load_from_cache(
            TTS_KOKORO_REPO_ID,
            TTS_KOKORO_MODEL_FILE,
        ),
            try_to_load_from_cache(
            TTS_KOKORO_REPO_ID,
            "config.json",
        ),
            try_to_load_from_cache(
            TTS_KOKORO_REPO_ID,
            f"voices/{preferences['kokoro_voice']}.pt",
        ),
        )

        modelReady = all(isinstance(
            path,
            str,
        ) for path in modelPaths)

        kokoroMessage = (
            "Kokoro package and selected model voice are cached locally."
            if modelReady else "Kokoro package is installed; selected model/voice must be downloaded once before offline use."
        )

    except ImportError:

        kokoroInstalled = False

        modelReady = False

        kokoroMessage = ("Not installed. Add the optional Kokoro TTS package and model weights.")

    providers.append(
        {
            "id" : "kokoro",
            "name" : "Kokoro-82M",
            "tier" : "free",
            "available" : kokoroInstalled and modelReady,
            "configured" : kokoroInstalled,
            "message" : kokoroMessage,
            "voices" : list(
                TTS_KOKORO_VOICES,
            ),
            "setup_url" : TTS_KOKORO_SETUP_URL,
        },
    )

    elevenKey = os.getenv(
        "ELEVENLABS_API_KEY",
        "",
    ).strip()

    elevenReady = bool(
        elevenKey,
    )

    elevenAvailable = False

    elevenVoicesVerified = False

    elevenModelsVerified = False

    elevenVoices : list[dict[
        str,
        str
    ]] = []

    elevenModels : list[dict[
        str,
        str | float
    ]] = []

    elevenMessage = (
        "API key missing; set ELEVENLABS_API_KEY."
        if not elevenReady else "API key is configured."
    )

    if elevenReady:

        try:

            response = httpx.get(
                f"{TTS_ELEVENLABS_BASE_URL}/voices",
                headers = {
                    "xi-api-key" : elevenKey,
                },
                timeout = httpx.Timeout(
                    TTS_PROVIDER_STATUS_TIMEOUT_SECONDS,
                    connect = 2.0,
                ),
                follow_redirects = False,
            )

            if response.status_code == 200:

                elevenAvailable = True

                elevenVoicesVerified = True

                body = response.json()

                elevenVoices = [{
                    "voice_id" : item["voice_id"],
                    "name" : item["name"],
                } for item in body.get(
                    "voices",
                    [],
                ) if item.get(
                    "voice_id",
                ) and item.get(
                    "name",
                )]

                elevenMessage = f"Connected · {len(elevenVoices)} voices available."

                if not str(
                    preferences.get(
                        "elevenlabs_voice_id",
                        "",
                    ),
                ).strip():

                    elevenMessage += " Select a voice before speaking."

                modelResponse = httpx.get(
                    f"{TTS_ELEVENLABS_BASE_URL}/models",
                    headers = {
                        "xi-api-key" : elevenKey,
                    },
                    timeout = httpx.Timeout(
                        TTS_PROVIDER_STATUS_TIMEOUT_SECONDS,
                        connect = 2.0,
                    ),
                    follow_redirects = False,
                )

                if modelResponse.status_code == 200:

                    elevenModelsVerified = True

                    rateMap = {
                        str(
                        model["id"],
                    ): float(
                        model["usd_per_1k"],
                    )
                        for model in ELEVENLABS_MODELS
                    }

                    elevenModels = [{
                        "id" : str(
                            model["model_id"],
                        ),
                        "name" : str(
                            model.get(
                                "name",
                                model["model_id"],
                            ),
                        ),
                        "usd_per_1k" : rateMap.get(
                            str(
                                model["model_id"],
                            ),
                            0.08,
                        ),
                    } for model in modelResponse.json() if isinstance(
                        model,
                        dict,
                    ) and model.get(
                        "model_id",
                    ) and model.get(
                        "can_do_text_to_speech",
                    )]

                elif modelResponse.status_code >= 400:

                    logger.warning(
                        "ElevenLabs model lookup failed (HTTP %s): %s",
                        modelResponse.status_code,
                        modelResponse.text[:4000],
                    )

                if not elevenModels:

                    elevenModels = list(
                        ELEVENLABS_MODELS,
                    )

            else:

                logger.warning(
                    "ElevenLabs voice lookup failed (HTTP %s): %s",
                    response.status_code,
                    response.text[:4000],
                )

                if response.status_code == 401:

                    elevenMessage = (
                        "ElevenLabs rejected this API key (HTTP 401). Re-enter an active key; "
                        "a saved key can still be expired, revoked, or copied incorrectly.")

                elif response.status_code == 403:

                    elevenMessage = (
                        "ElevenLabs denied this API key (HTTP 403). Check its endpoint permissions "
                        "and any IP allowlist restrictions.")

                else:

                    elevenMessage = (
                        "ElevenLabs voice lookup returned "
                        f"HTTP {response.status_code}. Check the key and account access.")

        except (httpx.HTTPError, ValueError, KeyError) as error:

            elevenMessage = f"Could not check ElevenLabs right now: {error}"

    providers.append(
        {
            "id" : "elevenlabs",
            "name" : "ElevenLabs",
            "tier" : "premium",
            "available" : elevenAvailable,
            "configured" : elevenReady,
            "message" : elevenMessage,
            "voices" : elevenVoices,
            "voices_verified" : elevenVoicesVerified,
            "models" : elevenModels or list(
                ELEVENLABS_MODELS,
            ),
            "models_verified" : elevenModelsVerified,
            "setup_url" : TTS_ELEVENLABS_KEY_URL,
            "pricing_url" : TTS_ELEVENLABS_PRICING_URL,
        },
    )

    ollamaBase = str(
        preferences.get(
            "ollama_base_url",
            DEFAULT_PREFERENCES["ollama_base_url"],
        ),
    )

    ollamaReady = False

    ollamaVoices : list[str] = []

    ollamaMessage = "Ollama service unavailable."

    try:

        response = httpx.post(
            f"{ollamaBase}/api/show",
            json = {
                "model" : preferences.get(
                    "ollama_model",
                    "phonon",
                ),
            },
            timeout = httpx.Timeout(
                TTS_PROVIDER_STATUS_TIMEOUT_SECONDS,
                connect = 2.0,
            ),
        )

        if response.status_code == 200:

            details = response.json()

            capabilities = details.get(
                "capabilities",
                [],
            )

            ollamaReady = "speech" in capabilities

            rawVoices = details.get(
                "model_info",
                {},
            ).get(
                "voices",
                details.get(
                    "voices",
                    [],
                ),
            )

            if isinstance(
                rawVoices,
                dict,
            ):

                rawVoices = list(
                    rawVoices,
                )

            ollamaVoices = (
                [str(
                    voice,
                ) for voice in rawVoices]
                if isinstance(
                    rawVoices,
                    list,
                ) else [
                    "default",
                ]
            )

            ollamaMessage = (
                "Phonon speech model is installed."
                if ollamaReady else "Model found, but it does not expose speech capability."
            )

        elif response.status_code == 404:

            ollamaMessage = "Phonon model is not installed in Ollama."

    except (httpx.HTTPError, ValueError) as error:

        ollamaMessage = f"Ollama is not reachable: {error}"

    providers.append(
        {
            "id" : "ollama_phonon",
            "name" : "Ollama Phonon",
            "tier" : "free",
            "available" : ollamaReady,
            "configured" : ollamaReady,
            "message" : ollamaMessage,
            "voices" : ollamaVoices,
            "models" : [
                "phonon",
            ],
            "setup_url" : TTS_OLLAMA_PHONON_MODEL_URL,
            "guide_url" : TTS_OLLAMA_SPEECH_GUIDE_URL,
        },
    )

    systemReady = _buildCommand(
        "en",
    ) is not None

    providers.append(
        {
            "id" : "system",
            "name" : "System voice",
            "tier" : "free",
            "available" : systemReady,
            "configured" : systemReady,
            "message" : (
                "Built-in operating system voice."
                if systemReady else "No system speech engine detected."
            ),
            "voices" : [],
        },
    )

    return providers
