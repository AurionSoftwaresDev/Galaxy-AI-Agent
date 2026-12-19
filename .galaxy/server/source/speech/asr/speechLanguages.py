"""Supported local speech languages and the user's saved recognition mode."""

import json
from threading import Lock

from source.config.databasePaths import SPEECH_LANGUAGE_PREFERENCES_PATH
from source.config.speechLanguageConfig import (
    SPEECH_DEFAULT_LANGUAGE,
    SPEECH_LANGUAGE_NAMES,
    SPEECH_PRIMARY_LANGUAGE_OPTIONS,
)

_PREFERENCES_PATH = SPEECH_LANGUAGE_PREFERENCES_PATH
_PREFERENCES_LOCK: Lock = Lock()


def speechLanguageOptions() -> list[dict[str, str]]:
    """Return app modes first, then languages exposed by the installed model."""

    options: list[dict[str, str]] = [
        {"code": code, "name": name} for code, name in SPEECH_PRIMARY_LANGUAGE_OPTIONS
    ]

    try:
        from faster_whisper.tokenizer import _LANGUAGE_CODES

        existing: set[str] = {option["code"] for option in options}

        remaining = sorted(
            (
                (
                    str(
                        code,
                    ),
                    SPEECH_LANGUAGE_NAMES.get(
                        str(
                            code,
                        ),
                        f"Language ({code})",
                    ),
                )
                for code in _LANGUAGE_CODES
                if str(
                    code,
                )
                not in existing
            ),
            key=lambda language: language[1].casefold(),
        )

        options.extend(
            {
                "code": code,
                "name": name,
            }
            for code, name in remaining
        )

    except (ImportError, AttributeError):
        # The standard choices remain available so the settings UI can still
        # explain model setup when the optional speech dependency is missing.
        pass

    return options


def isSupportedSpeechLanguage(
    language: str,
) -> bool:

    return any(option["code"] == language for option in speechLanguageOptions())


def getSpeechLanguagePreference() -> str:

    with _PREFERENCES_LOCK:
        try:
            saved = json.loads(
                _PREFERENCES_PATH.read_text(
                    encoding="utf-8",
                ),
            )

            language = (
                saved.get(
                    "language",
                )
                if isinstance(
                    saved,
                    dict,
                )
                else None
            )

        except (OSError, json.JSONDecodeError):
            language = None

    return (
        language
        if isinstance(
            language,
            str,
        )
        and isSupportedSpeechLanguage(
            language,
        )
        else SPEECH_DEFAULT_LANGUAGE
    )


def saveSpeechLanguagePreference(
    language: str,
) -> str:

    if not isSupportedSpeechLanguage(
        language,
    ):
        raise ValueError(
            "The selected language is not supported by the installed speech model.",
        )

    with _PREFERENCES_LOCK:
        _PREFERENCES_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        temporaryPath = _PREFERENCES_PATH.with_suffix(
            ".tmp",
        )

        temporaryPath.write_text(
            json.dumps(
                {
                    "language": language,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        temporaryPath.replace(
            _PREFERENCES_PATH,
        )

    return language
