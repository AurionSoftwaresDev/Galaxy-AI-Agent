"""Persistence and monthly accounting for TTS preferences and usage."""

import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any

from source.config.databasePaths import TTS_PREFERENCES_PATH, TTS_USAGE_PATH
from source.config.ttsConfigurations import (
    TTS_ELEVENLABS_MODELS,
    TTS_PREFERENCES_DEFAULTS,
)

PREFERENCE_PATH : Path = TTS_PREFERENCES_PATH
USAGE_PATH : Path = TTS_USAGE_PATH
DEFAULT_PREFERENCES : dict[
    str,
    object
] = TTS_PREFERENCES_DEFAULTS
ELEVENLABS_MODELS = TTS_ELEVENLABS_MODELS
_STATE_LOCK : Lock = Lock()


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

    try:

        value = json.loads(
            path.read_text(
                encoding = "utf-8",
            ),
        )

        return value if isinstance(
            value,
            dict,
        ) else fallback.copy()

    except (OSError, json.JSONDecodeError):

        return fallback.copy()


def getPreferences() -> dict[
    str,
    Any
]:

    with _STATE_LOCK:

        return {
            **DEFAULT_PREFERENCES,
            **_readJson(
                PREFERENCE_PATH,
                DEFAULT_PREFERENCES,
            ),
        }


def _writeJson(
    path : Path,
    value : dict[
        str,
        Any
    ],
) -> None:

    path.parent.mkdir(
        parents = True,
        exist_ok = True,
    )

    temporary = path.with_suffix(
        ".tmp",
    )

    temporary.write_text(
        json.dumps(
            value,
            ensure_ascii = False,
            indent = 2,
        ),
        encoding = "utf-8",
    )

    temporary.replace(
        path,
    )


def savePreferences(
    updates : dict[
        str,
        Any
    ],
) -> dict[
    str,
    Any
]:

    allowed = {
        "provider",
        "tier",
        "fallbacks",
        "kokoro_voice",
        "ollama_base_url",
        "ollama_model",
        "ollama_voice",
        "elevenlabs_model",
        "elevenlabs_voice_id",
        "free_monthly_characters",
        "premium_monthly_characters",
        "premium_monthly_local_characters",
        "premium_monthly_spend_usd",
        "tts_max_chars",
    }

    current = getPreferences()

    current.update(
        {key: value for key, value in updates.items() if key in allowed},
    )

    if current["provider"] not in ("kokoro", "elevenlabs", "ollama_phonon", "system"):

        raise ValueError(
            "Unknown TTS provider.",
        )

    if current["tier"] not in ("free", "premium"):

        raise ValueError(
            "TTS usage tier must be free or premium.",
        )

    if not isinstance(
        current["fallbacks"],
        list,
    ):

        raise ValueError(
            "TTS fallbacks must be a list.",
        )

    current["fallbacks"] = [
        provider for provider in current["fallbacks"]
        if provider in ("kokoro", "elevenlabs", "ollama_phonon",
                        "system") and provider != "system" and provider != current["provider"]
    ]

    for key, minimum, maximum in (
        ("free_monthly_characters", 0, 10_000_000),
        ("premium_monthly_characters", 0, 10_000_000),
        ("premium_monthly_local_characters", 0, 100_000_000),
        ("tts_max_chars", 100, 12_000),
    ):

        current[key] = max(
            minimum,
            min(
                maximum,
                int(
                    current[key],
                ),
            ),
        )

    current["premium_monthly_spend_usd"] = max(
        0.0,
        min(
            100.0,
            float(
                current["premium_monthly_spend_usd"],
            ),
        ),
    )

    current["ollama_base_url"] = str(
        current["ollama_base_url"],
    ).rstrip(
        "/",
    )

    current["ollama_model"] = str(
        current["ollama_model"],
    ).strip()[:120]

    current["ollama_voice"] = str(
        current["ollama_voice"],
    ).strip()[:80]

    current["kokoro_voice"] = str(
        current["kokoro_voice"],
    ).strip()[:80]

    current["elevenlabs_voice_id"] = str(
        current["elevenlabs_voice_id"],
    ).strip()[:120]

    with _STATE_LOCK:

        _writeJson(
            PREFERENCE_PATH,
            current,
        )

    return current


def _usageMonth() -> str:

    return datetime.now(
        timezone.utc,
    ).strftime(
        "%Y-%m",
    )


def _usageData(
    path : Path | None = None,
) -> dict[
    str,
    Any
]:

    usage = _readJson(
        path or USAGE_PATH,
        {},
    )

    if usage.get(
        "month",
    ) != _usageMonth():

        return {
            "month" : _usageMonth(),
            "characters" : {},
            "estimated_spend_usd" : 0.0,
        }

    usage.setdefault(
        "characters",
        {},
    )

    usage.setdefault(
        "estimated_spend_usd",
        0.0,
    )

    return usage


def _estimateElevenCost(
    characters : int,
    model : str,
) -> float:

    pricing = next(
        (item for item in ELEVENLABS_MODELS if item["id"] == model),
        ELEVENLABS_MODELS[0],
    )

    return characters / 1000 * float(
        pricing["usd_per_1k"],
    )


def _recordUsage(
    provider : str,
    characters : int,
    estimatedCost : float = 0.0,
    path : Path | None = None,
) -> None:

    with _STATE_LOCK:

        usage = _usageData(
            path,
        )

        usage["characters"][provider] = (int(
            usage["characters"].get(
                provider,
                0,
            ),
        ) + characters)

        usage["estimated_spend_usd"] = round(
            float(
                usage.get(
                    "estimated_spend_usd",
                    0.0,
                ),
            ) + estimatedCost,
            6,
        )

        _writeJson(
            path or USAGE_PATH,
            usage,
        )


def _reserveElevenUsage(
    characters : int,
    model : str,
    characterCap : int,
    spendCap : float,
    path : Path | None = None,
) -> bool:

    estimatedCost = _estimateElevenCost(
        characters,
        model,
    )

    with _STATE_LOCK:

        usage = _usageData(
            path,
        )

        used = int(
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

        if used + characters > characterCap or spend + estimatedCost > spendCap:

            return False

        usage["characters"]["elevenlabs"] = used + characters

        usage["estimated_spend_usd"] = round(
            spend + estimatedCost,
            6,
        )

        _writeJson(
            path or USAGE_PATH,
            usage,
        )

    return True


def _releaseElevenUsage(
    characters : int,
    model : str,
    path : Path | None = None,
) -> None:
    
    """Release a cloud reservation when no generation could have been billed."""

    estimatedCost = _estimateElevenCost(
        characters,
        model,
    )

    with _STATE_LOCK:

        usage = _usageData(
            path,
        )

        used = int(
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

        usage["characters"]["elevenlabs"] = max(
            0,
            used - characters,
        )

        usage["estimated_spend_usd"] = round(
            max(
                0.0,
                spend - estimatedCost,
            ),
            6,
        )

        _writeJson(
            path or USAGE_PATH,
            usage,
        )
