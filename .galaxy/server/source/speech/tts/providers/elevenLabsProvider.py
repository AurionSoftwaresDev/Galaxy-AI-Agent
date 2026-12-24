"""ElevenLabs HTTP synthesis and PCM playback adapter."""

import os
from typing import Any

import httpx
import numpy

from source.config.ttsConfigurations import TTS_ELEVENLABS_BASE_URL
from source.speech.tts.providerErrors import ElevenLabsRequestError
from source.speech.tts.providers.audioPlayback import _audioPlay


def playElevenLabs(
    text : str,
    preferences : dict[
        str,
        Any
    ],
    audioPlayer = None,
) -> bool:

    if audioPlayer is None:

        audioPlayer = _audioPlay

    apiKey = os.getenv(
        "ELEVENLABS_API_KEY",
        "",
    ).strip()

    voiceId = str(
        preferences.get(
            "elevenlabs_voice_id",
            "",
        ),
    ).strip()

    if not apiKey:

        raise RuntimeError(
            "ElevenLabs API key is missing. Set ELEVENLABS_API_KEY in Galaxy Environment settings.",
        )

    if not voiceId:

        raise RuntimeError(
            "Select an ElevenLabs voice ID in Voice & TTS before use.",
        )

    modelId = str(
        preferences.get(
            "elevenlabs_model",
            "eleven_turbo_v2_5",
        ),
    )

    url = f"{TTS_ELEVENLABS_BASE_URL}/text-to-speech/{voiceId}?output_format=pcm_24000"

    try:

        response = httpx.post(
            url,
            headers = {
                "xi-api-key" : apiKey,
                "Content-Type" : "application/json",
            },
            json = {
                "text" : text,
                "model_id" : modelId,
                "voice_settings" : {
                    "stability" : 0.55,
                    "similarity_boost" : 0.75,
                },
            },
            timeout = httpx.Timeout(
                45.0,
                connect = 8.0,
            ),
            follow_redirects = False,
        )

    except (
        httpx.ConnectError,
        httpx.ConnectTimeout,
        httpx.PoolTimeout,
        httpx.InvalidURL,
        httpx.UnsupportedProtocol,
    ) as error:

        raise ElevenLabsRequestError(
            f"ElevenLabs request could not connect: {error}",
            rollbackReservation = True,
        ) from error

    except httpx.HTTPError as error:

        # A read/write timeout can happen after ElevenLabs accepted the request;
        # keep its reservation to avoid undercounting a possibly billed generation.
        raise ElevenLabsRequestError(
            f"ElevenLabs request outcome is uncertain: {error}",
            rollbackReservation = False,
        ) from error

    if response.status_code >= 400:

        if response.status_code == 401:

            message = "ElevenLabs rejected the API key (HTTP 401)."

        elif response.status_code == 403:

            message = ("ElevenLabs denied the request (HTTP 403); check API permissions "
                       "and IP allowlist restrictions.")

        else:

            message = f"ElevenLabs request failed (HTTP {response.status_code})."

        raise ElevenLabsRequestError(
            message,
            rollbackReservation = True,
            responseDetail = response.text[:4000],
        )

    if not response.content or len(
        response.content,
    ) % 2:

        raise RuntimeError(
            "ElevenLabs returned an invalid PCM audio payload.",
        )

    samples = (numpy.frombuffer(
        response.content,
        dtype = "<i2",
    ).astype(
        numpy.float32,
    ) / 32768.0)

    return audioPlayer(
        samples,
        24000,
    )