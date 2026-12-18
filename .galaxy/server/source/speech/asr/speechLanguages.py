"""Supported local speech languages and the user's saved recognition mode."""

import json
from pathlib import Path
from threading import Lock

from source.config.databasePaths import DATABASES_ROOT_PATH

_PREFERENCES_PATH : Path = DATABASES_ROOT_PATH / "speech_preferences.json"
_PREFERENCES_LOCK : Lock = Lock()
_DEFAULT_LANGUAGE : str = "hinglish"
_LANGUAGE_NAMES : dict[str, str] = {
    "af": "Afrikaans", "am": "Amharic", "ar": "Arabic", "as": "Assamese",
    "az": "Azerbaijani", "ba": "Bashkir", "be": "Belarusian", "bg": "Bulgarian",
    "bn": "Bengali", "bo": "Tibetan", "br": "Breton", "bs": "Bosnian",
    "ca": "Catalan", "cs": "Czech", "cy": "Welsh", "da": "Danish",
    "de": "German", "el": "Greek", "en": "English", "es": "Spanish",
    "et": "Estonian", "eu": "Basque", "fa": "Persian", "fi": "Finnish",
    "fo": "Faroese", "fr": "French", "gl": "Galician", "gu": "Gujarati",
    "ha": "Hausa", "haw": "Hawaiian", "he": "Hebrew", "hi": "Hindi",
    "hr": "Croatian", "ht": "Haitian Creole", "hu": "Hungarian", "hy": "Armenian",
    "id": "Indonesian", "is": "Icelandic", "it": "Italian", "ja": "Japanese",
    "jw": "Javanese", "ka": "Georgian", "kk": "Kazakh", "km": "Khmer",
    "kn": "Kannada", "ko": "Korean", "la": "Latin", "lb": "Luxembourgish",
    "ln": "Lingala", "lo": "Lao", "lt": "Lithuanian", "lv": "Latvian",
    "mg": "Malagasy", "mi": "Maori", "mk": "Macedonian", "ml": "Malayalam",
    "mn": "Mongolian", "mr": "Marathi", "ms": "Malay", "mt": "Maltese",
    "my": "Myanmar", "ne": "Nepali", "nl": "Dutch", "nn": "Nynorsk",
    "no": "Norwegian", "oc": "Occitan", "pa": "Punjabi", "pl": "Polish",
    "ps": "Pashto", "pt": "Portuguese", "ro": "Romanian", "ru": "Russian",
    "sa": "Sanskrit", "sd": "Sindhi", "si": "Sinhala", "sk": "Slovak",
    "sl": "Slovenian", "sn": "Shona", "so": "Somali", "sq": "Albanian",
    "sr": "Serbian", "su": "Sundanese", "sv": "Swedish", "sw": "Swahili",
    "ta": "Tamil", "te": "Telugu", "tg": "Tajik", "th": "Thai",
    "tk": "Turkmen", "tl": "Tagalog", "tr": "Turkish", "tt": "Tatar",
    "uk": "Ukrainian", "ur": "Urdu", "uz": "Uzbek", "vi": "Vietnamese",
    "yi": "Yiddish", "yo": "Yoruba", "yue": "Cantonese", "zh": "Chinese",
}


def speechLanguageOptions() -> list[dict[str, str]]:

    """Return app modes first, then languages exposed by the installed model."""

    options : list[dict[str, str]] = [
        {"code" : "auto", "name" : "Auto"},
        {"code" : "hinglish", "name" : "Hinglish"},
        {"code" : "en", "name" : "English"},
        {"code" : "hi", "name" : "Hindi"},
    ]

    try:

        from faster_whisper.tokenizer import _LANGUAGE_CODES

        existing : set[str] = {option["code"] for option in options}
        remaining = sorted(
            (
                (str(code), _LANGUAGE_NAMES.get(str(code), f"Language ({code})"))
                for code in _LANGUAGE_CODES
                if str(code) not in existing
            ),
            key = lambda language: language[1].casefold(),
        )
        options.extend({"code" : code, "name" : name} for code, name in remaining)

    except (ImportError, AttributeError):

        # The standard choices remain available so the settings UI can still
        # explain model setup when the optional speech dependency is missing.
        pass

    return options


def isSupportedSpeechLanguage(language : str) -> bool:

    return any(option["code"] == language for option in speechLanguageOptions())


def getSpeechLanguagePreference() -> str:

    with _PREFERENCES_LOCK:

        try:

            saved = json.loads(_PREFERENCES_PATH.read_text(encoding = "utf-8"))
            language = saved.get("language") if isinstance(saved, dict) else None

        except (OSError, json.JSONDecodeError):

            language = None

    return language if isinstance(language, str) and isSupportedSpeechLanguage(language) else _DEFAULT_LANGUAGE


def saveSpeechLanguagePreference(language : str) -> str:

    if not isSupportedSpeechLanguage(language):

        raise ValueError("The selected language is not supported by the installed speech model.")

    with _PREFERENCES_LOCK:

        _PREFERENCES_PATH.parent.mkdir(parents = True, exist_ok = True)
        temporaryPath = _PREFERENCES_PATH.with_suffix(".tmp")
        temporaryPath.write_text(
            json.dumps({"language" : language}, ensure_ascii = False, indent = 2),
            encoding = "utf-8",
        )
        temporaryPath.replace(_PREFERENCES_PATH)

    return language
