"""Local Ollama Phonon speech adapter."""

from typing import Any

import httpx

from source.speech.tts.providers.audioPlayback import _playWavBytes


def playOllamaPhonon(
    text : str,
    preferences : dict[
        str,
        Any
    ],
    wavPlayer = None,
) -> bool:

    if wavPlayer is None:

        wavPlayer = _playWavBytes

    baseUrl = str(
        preferences.get(
            "ollama_base_url",
            "http://127.0.0.1:11434",
        ),
    ).rstrip(
        "/",
    )

    model = str(
        preferences.get(
            "ollama_model",
            "phonon",
        ),
    ).strip()

    voice = str(
        preferences.get(
            "ollama_voice",
            "default",
        ),
    ).strip()

    response = httpx.post(
        f"{baseUrl}/v1/audio/speech",
        json = {
            "model" : model,
            "input" : text,
            "voice" : voice,
            "response_format" : "wav",
        },
        timeout = httpx.Timeout(
            90.0,
            connect = 2.5,
        ),
    )

    if response.status_code >= 400:

        raise RuntimeError(
            f"Ollama Phonon request failed ({response.status_code}): {response.text[:250]}",
        )

    return wavPlayer(
        response.content,
    )
