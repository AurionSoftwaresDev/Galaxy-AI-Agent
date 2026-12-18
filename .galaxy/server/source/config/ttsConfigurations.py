"""Independent provider defaults and endpoint limits for desktop TTS."""

TTS_PREFERENCES_DEFAULTS : dict[str, object] = {
    "provider": "kokoro",
    "tier": "free",
    "fallbacks": ["kokoro", "ollama_phonon"],
    "kokoro_voice": "af_heart",
    "ollama_base_url": "http://127.0.0.1:11434",
    "ollama_model": "phonon",
    "ollama_voice": "default",
    "elevenlabs_model": "eleven_turbo_v2_5",
    "elevenlabs_voice_id": "",
    "free_monthly_characters": 100000,
    "premium_monthly_characters": 10000,
    "premium_monthly_local_characters": 1000000,
    "premium_monthly_spend_usd": 0.8,
    "tts_max_chars": 1500,
}

TTS_KOKORO_VOICES : tuple[str, ...] = (
    "af_heart",
    "af_bella",
    "af_nicole",
    "af_sarah",
    "af_sky",
    "am_adam",
    "am_michael",
    "bf_emma",
    "bf_isabella",
    "bm_george",
    "bm_lewis",
)

TTS_KOKORO_LANGUAGE_CODES : dict[str, str] = {
    "af": "a",
    "am": "a",
    "bf": "b",
    "bm": "b",
    "ef": "e",
    "em": "e",
    "ff": "f",
    "hf": "h",
    "hm": "h",
    "if": "i",
    "im": "i",
    "jf": "j",
    "jm": "j",
    "pf": "p",
    "pm": "p",
    "zf": "z",
    "zm": "z",
}

TTS_ELEVENLABS_MODELS : tuple[dict[str, str | float], ...] = (
    {
        "id": "eleven_v3", 
        "name": "Eleven v3 · expressive", 
        "usd_per_1k": 0.08
    },
    {
        "id": "eleven_multilingual_v2", 
        "name": "Multilingual v2", 
        "usd_per_1k": 0.08
    },
    {
        "id": "eleven_turbo_v2_5", 
        "name": "Turbo v2.5 · lower cost", 
        "usd_per_1k": 0.04
    },
    {
        "id": "eleven_flash_v2_5", 
        "name": "Flash v2.5 · low latency", 
        "usd_per_1k": 0.04
    },
)

TTS_KOKORO_SETUP_URL  : str = "https://github.com/hexgrad/kokoro"
TTS_KOKORO_REPO_ID : str = "hexgrad/Kokoro-82M"
TTS_KOKORO_MODEL_FILE : str = "kokoro-v1_0.pth"
TTS_OLLAMA_SPEECH_GUIDE_URL : str = "https://docs.ollama.com/capabilities/speech"
TTS_OLLAMA_PHONON_MODEL_URL : str = "https://ollama.com/library/phonon"
TTS_ELEVENLABS_PRICING_URL : str = "https://elevenlabs.io/pricing/api"
TTS_ELEVENLABS_BASE_URL : str = "https://api.elevenlabs.io/v1"
TTS_ELEVENLABS_KEY_URL : str = "https://elevenlabs.io/app/settings/api-keys"
TTS_OLLAMA_MAX_CHARS : int = 4096
TTS_PROVIDER_STATUS_TIMEOUT_SECONDS : float = 5.0
