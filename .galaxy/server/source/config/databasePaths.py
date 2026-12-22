from pathlib import Path

from source.config.RootPaths import BACKEND_PATH

DATABASES_ROOT_PATH : Path = BACKEND_PATH / "databases"

MEMORY_STORE_PATH : Path = DATABASES_ROOT_PATH / "memory.db"
CHAT_STORE_PATH : Path = DATABASES_ROOT_PATH / "chats.db"

PERSONAL_TASKS_PATH : Path = DATABASES_ROOT_PATH / "personal_tasks.db"
WEATHER_LOCATION_PATH : Path = DATABASES_ROOT_PATH / "weather-location.json"

SPEECH_LANGUAGE_PREFERENCES_PATH : Path = DATABASES_ROOT_PATH / "speech_preferences.json"
SPEECH_MODELS_PATH : Path = DATABASES_ROOT_PATH / "speech_models"

TTS_PREFERENCES_PATH : Path = DATABASES_ROOT_PATH / "tts_preferences.json"
TTS_USAGE_PATH : Path = DATABASES_ROOT_PATH / "tts_usage.json"

CACHE_STORE_PATH : Path = BACKEND_PATH / "cache"
