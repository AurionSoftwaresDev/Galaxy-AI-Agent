"""Optional, independent text-to-speech provider integrations."""

import importlib.util
import io
import json
import os
import subprocess
import time
import wave
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any

import httpx
import numpy

from source.config.databasePaths import DATABASES_ROOT_PATH
from source.config.ttsConfigurations import (
    TTS_ELEVENLABS_BASE_URL,
    TTS_ELEVENLABS_KEY_URL,
    TTS_ELEVENLABS_MODELS,
    TTS_ELEVENLABS_PRICING_URL,
    TTS_KOKORO_LANGUAGE_CODES,
    TTS_KOKORO_MODEL_FILE,
    TTS_KOKORO_REPO_ID,
    TTS_KOKORO_SETUP_URL,
    TTS_KOKORO_VOICES,
    TTS_OLLAMA_MAX_CHARS,
    TTS_OLLAMA_PHONON_MODEL_URL,
    TTS_OLLAMA_SPEECH_GUIDE_URL,
    TTS_PREFERENCES_DEFAULTS,
    TTS_PROVIDER_STATUS_TIMEOUT_SECONDS,
)
from source.speech.core import speechState
from source.speech.core.speechConfig import SpeechConfig
from source.speech.tts.textToSpeech import cleanTextForSpeech, detectSpeechLanguage
from source.utils.logger import logger

PREFERENCE_PATH: Path = DATABASES_ROOT_PATH / "tts_preferences.json"
USAGE_PATH: Path = DATABASES_ROOT_PATH / "tts_usage.json"
_STATE_LOCK: Lock = Lock()
_MODEL_LOCK: Lock = Lock()
_KOKORO_PIPELINES: dict[str, Any] = {}
_KOKORO_MODEL: Any = None
_STATUS_CACHE: tuple[float, list[dict[str, Any]]] | None = None
_STATUS_CACHE_LOCK: Lock = Lock()
DEFAULT_PREFERENCES: dict[str, Any] = TTS_PREFERENCES_DEFAULTS
KOKORO_VOICES: tuple[str, ...] = TTS_KOKORO_VOICES
KOKORO_LANGUAGE_CODES: dict[str, str] = TTS_KOKORO_LANGUAGE_CODES
ELEVENLABS_MODELS = TTS_ELEVENLABS_MODELS


@dataclass
class ProviderResult:
    success: bool
    provider: str
    message: str
    fallback: bool = False


class ElevenLabsRequestError(RuntimeError):
    """Provider request failure with reservation and diagnostic metadata."""

    def __init__(
        self,
        message: str,
        *,
        rollbackReservation: bool,
        responseDetail: str = "",
    ) -> None:
        super().__init__(message)
        self.rollbackReservation: bool = rollbackReservation
        self.responseDetail: str = responseDetail


def _readJson(path: Path, fallback: dict[str, Any]) -> dict[str, Any]:

    try:
        value = json.loads(path.read_text(encoding="utf-8"))

        return value if isinstance(value, dict) else fallback.copy()

    except (OSError, json.JSONDecodeError):
        return fallback.copy()


def getPreferences() -> dict[str, Any]:

    with _STATE_LOCK:
        return {
            **DEFAULT_PREFERENCES,
            **_readJson(PREFERENCE_PATH, DEFAULT_PREFERENCES),
        }


def _writeJson(path: Path, value: dict[str, Any]) -> None:

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    temporary.replace(path)


def savePreferences(updates: dict[str, Any]) -> dict[str, Any]:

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
    current.update({key: value for key, value in updates.items() if key in allowed})

    if current["provider"] not in ("kokoro", "elevenlabs", "ollama_phonon", "system"):
        raise ValueError("Unknown TTS provider.")

    if current["tier"] not in ("free", "premium"):
        raise ValueError("TTS usage tier must be free or premium.")

    if not isinstance(current["fallbacks"], list):
        raise ValueError("TTS fallbacks must be a list.")

    current["fallbacks"] = [
        provider
        for provider in current["fallbacks"]
        if provider in ("kokoro", "elevenlabs", "ollama_phonon", "system")
        and provider != "system"
        and provider != current["provider"]
    ]

    for key, minimum, maximum in (
        ("free_monthly_characters", 0, 10_000_000),
        ("premium_monthly_characters", 0, 10_000_000),
        ("premium_monthly_local_characters", 0, 100_000_000),
        ("tts_max_chars", 100, 12_000),
    ):
        current[key] = max(minimum, min(maximum, int(current[key])))

    current["premium_monthly_spend_usd"] = max(
        0.0,
        min(100.0, float(current["premium_monthly_spend_usd"])),
    )
    current["ollama_base_url"] = str(current["ollama_base_url"]).rstrip("/")
    current["ollama_model"] = str(current["ollama_model"]).strip()[:120]
    current["ollama_voice"] = str(current["ollama_voice"]).strip()[:80]
    current["kokoro_voice"] = str(current["kokoro_voice"]).strip()[:80]
    current["elevenlabs_voice_id"] = str(current["elevenlabs_voice_id"]).strip()[:120]

    with _STATE_LOCK:
        _writeJson(PREFERENCE_PATH, current)

    invalidateProviderStatusCache()

    return current


def _usageMonth() -> str:

    from datetime import datetime, timezone

    return datetime.now(timezone.utc).strftime("%Y-%m")


def _usageData() -> dict[str, Any]:

    usage = _readJson(USAGE_PATH, {})

    if usage.get("month") != _usageMonth():
        return {"month": _usageMonth(), "characters": {}, "estimated_spend_usd": 0.0}

    usage.setdefault("characters", {})
    usage.setdefault("estimated_spend_usd", 0.0)

    return usage


def _estimateElevenCost(characters: int, model: str) -> float:

    pricing = next(
        (item for item in ELEVENLABS_MODELS if item["id"] == model),
        ELEVENLABS_MODELS[0],
    )

    return characters / 1000 * float(pricing["usd_per_1k"])


def _audioPlay(samples: numpy.ndarray, sampleRate: int) -> bool:

    try:
        import sounddevice

    except ImportError as error:
        raise RuntimeError(
            "Audio playback needs the existing sounddevice dependency."
        ) from error

    speechState.playbackStopEvent.clear()
    speechState.setSpeaking(True)

    try:
        with sounddevice.OutputStream(
            samplerate=sampleRate,
            channels=1 if samples.ndim == 1 else samples.shape[1],
            dtype="float32",
        ) as stream:
            for offset in range(0, len(samples), 1024):
                if speechState.playbackStopEvent.is_set():
                    break

                stream.write(samples[offset : offset + 1024])

        return True

    finally:
        speechState.setSpeaking(False)
        speechState.playbackStopEvent.clear()


def _playWavBytes(data: bytes) -> bool:

    with wave.open(io.BytesIO(data), "rb") as source:
        channels = source.getnchannels()
        sampleRate = source.getframerate()
        width = source.getsampwidth()
        raw = source.readframes(source.getnframes())

    if width == 2:
        samples = numpy.frombuffer(raw, dtype="<i2").astype(numpy.float32) / 32768.0

    elif width == 4:
        samples = (
            numpy.frombuffer(raw, dtype="<i4").astype(numpy.float32) / 2147483648.0
        )

    else:
        raise RuntimeError(f"Unsupported generated audio sample width: {width}")

    samples = samples.reshape((-1, channels)) if channels > 1 else samples

    return _audioPlay(samples, sampleRate)


def _playKokoro(text: str, voice: str) -> bool:

    if voice not in KOKORO_VOICES:
        raise RuntimeError("Choose an available Kokoro voice in the TTS panel.")

    try:
        from huggingface_hub import try_to_load_from_cache
        from kokoro import KModel, KPipeline

    except ImportError as error:
        raise RuntimeError(
            "Kokoro or Hugging Face Hub is not installed. Follow the offline Kokoro setup guide."
        ) from error

    modelPath = try_to_load_from_cache(TTS_KOKORO_REPO_ID, TTS_KOKORO_MODEL_FILE)
    modelConfigPath = try_to_load_from_cache(TTS_KOKORO_REPO_ID, "config.json")
    voicePath = try_to_load_from_cache(TTS_KOKORO_REPO_ID, f"voices/{voice}.pt")

    if not all(
        isinstance(path, str) for path in (modelPath, modelConfigPath, voicePath)
    ):
        raise RuntimeError(
            "Kokoro model files are not cached locally. Install/download the Kokoro-82M "
            "model and selected voice once, then retry. No model download was started automatically."
        )

    langCode = KOKORO_LANGUAGE_CODES.get(voice[:2], "a")

    global _KOKORO_MODEL

    with _MODEL_LOCK:
        pipeline = _KOKORO_PIPELINES.get(langCode)

        if pipeline is None:
            if _KOKORO_MODEL is None:
                _KOKORO_MODEL = KModel(
                    repo_id=TTS_KOKORO_REPO_ID,
                    config=modelConfigPath,
                    model=modelPath,
                ).eval()

            pipeline = KPipeline(
                lang_code=langCode, repo_id=TTS_KOKORO_REPO_ID, model=_KOKORO_MODEL
            )
            _KOKORO_PIPELINES[langCode] = pipeline

    speechState.playbackStopEvent.clear()
    speechState.setSpeaking(True)

    try:
        for _, _, generated in pipeline(text, voice=voicePath):
            if speechState.playbackStopEvent.is_set():
                return True

            audio = generated.audio.detach().cpu().numpy()

            if not _audioPlay(audio, 24000):
                return False

        return True

    finally:
        speechState.setSpeaking(False)
        speechState.playbackStopEvent.clear()


def _playElevenLabs(text: str, preferences: dict[str, Any]) -> bool:

    apiKey = os.getenv("ELEVENLABS_API_KEY", "").strip()
    voiceId = str(preferences.get("elevenlabs_voice_id", "")).strip()

    if not apiKey:
        raise RuntimeError(
            "ElevenLabs API key is missing. Set ELEVENLABS_API_KEY in the backend .env file."
        )

    if not voiceId:
        raise RuntimeError("Select an ElevenLabs voice ID in Voice & TTS before use.")

    modelId = str(preferences.get("elevenlabs_model", "eleven_turbo_v2_5"))
    url = f"{TTS_ELEVENLABS_BASE_URL}/text-to-speech/{voiceId}?output_format=pcm_24000"

    try:
        response = httpx.post(
            url,
            headers={"xi-api-key": apiKey, "Content-Type": "application/json"},
            json={
                "text": text,
                "model_id": modelId,
                "voice_settings": {"stability": 0.55, "similarity_boost": 0.75},
            },
            timeout=httpx.Timeout(45.0, connect=8.0),
            follow_redirects=False,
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
            rollbackReservation=True,
        ) from error

    except httpx.HTTPError as error:
        # A read/write timeout can happen after ElevenLabs accepted the request;
        # keep its reservation to avoid undercounting a possibly billed generation.
        raise ElevenLabsRequestError(
            f"ElevenLabs request outcome is uncertain: {error}",
            rollbackReservation=False,
        ) from error

    if response.status_code >= 400:
        if response.status_code == 401:
            message = "ElevenLabs rejected the API key (HTTP 401)."

        elif response.status_code == 403:
            message = (
                "ElevenLabs denied the request (HTTP 403); check API permissions "
                "and IP allowlist restrictions."
            )

        else:
            message = f"ElevenLabs request failed (HTTP {response.status_code})."

        raise ElevenLabsRequestError(
            message,
            rollbackReservation=True,
            responseDetail=response.text[:4000],
        )

    if not response.content or len(response.content) % 2:
        raise RuntimeError("ElevenLabs returned an invalid PCM audio payload.")

    samples = (
        numpy.frombuffer(response.content, dtype="<i2").astype(numpy.float32) / 32768.0
    )

    return _audioPlay(samples, 24000)


def _playOllama(text: str, preferences: dict[str, Any]) -> bool:

    baseUrl = str(preferences.get("ollama_base_url", "http://127.0.0.1:11434")).rstrip(
        "/"
    )
    model = str(preferences.get("ollama_model", "phonon")).strip()
    voice = str(preferences.get("ollama_voice", "default")).strip()
    response = httpx.post(
        f"{baseUrl}/v1/audio/speech",
        json={"model": model, "input": text, "voice": voice, "response_format": "wav"},
        timeout=httpx.Timeout(90.0, connect=2.5),
    )

    if response.status_code >= 400:
        raise RuntimeError(
            f"Ollama Phonon request failed ({response.status_code}): {response.text[:250]}"
        )

    return _playWavBytes(response.content)


def _playSystem(text: str, config: SpeechConfig) -> bool:

    from source.speech.tts.textToSpeech import _buildCommand

    built = _buildCommand(detectSpeechLanguage(text))

    if built is None:
        raise RuntimeError("System speech engine is unavailable.")

    backend, command, extraEnvironment = built
    environment = {**os.environ, **extraEnvironment}
    speechState.playbackStopEvent.clear()
    speechState.setSpeaking(True)

    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=environment,
        )
        assert process.stdin is not None
        process.stdin.write(text.encode("utf-8"))
        process.stdin.close()

        while process.poll() is None:
            if speechState.playbackStopEvent.is_set():
                process.terminate()

                try:
                    process.wait(timeout=2)

                except subprocess.TimeoutExpired:
                    process.kill()

                return True

            time.sleep(0.1)

        if process.returncode != 0:
            raise RuntimeError(f"{backend} exited with code {process.returncode}.")

        return True

    finally:
        speechState.setSpeaking(False)
        speechState.playbackStopEvent.clear()


def _providerAvailability(preferences: dict[str, Any]) -> list[dict[str, Any]]:

    providers: list[dict[str, Any]] = []

    try:
        kokoroInstalled = importlib.util.find_spec("kokoro") is not None
        if not kokoroInstalled:
            raise ImportError

        from huggingface_hub import try_to_load_from_cache

        modelPaths = (
            try_to_load_from_cache(TTS_KOKORO_REPO_ID, TTS_KOKORO_MODEL_FILE),
            try_to_load_from_cache(TTS_KOKORO_REPO_ID, "config.json"),
            try_to_load_from_cache(
                TTS_KOKORO_REPO_ID, f"voices/{preferences['kokoro_voice']}.pt"
            ),
        )
        modelReady = all(isinstance(path, str) for path in modelPaths)
        kokoroMessage = (
            "Kokoro package and selected model voice are cached locally."
            if modelReady
            else "Kokoro package is installed; selected model/voice must be downloaded once before offline use."
        )

    except ImportError:
        kokoroInstalled = False
        modelReady = False
        kokoroMessage = (
            "Not installed. Add the optional Kokoro TTS package and model weights."
        )

    providers.append(
        {
            "id": "kokoro",
            "name": "Kokoro-82M",
            "tier": "free",
            "available": kokoroInstalled and modelReady,
            "configured": kokoroInstalled,
            "message": kokoroMessage,
            "voices": list(KOKORO_VOICES),
            "setup_url": TTS_KOKORO_SETUP_URL,
        }
    )

    elevenKey = os.getenv("ELEVENLABS_API_KEY", "").strip()
    elevenReady = bool(elevenKey)
    elevenAvailable = False
    elevenVoicesVerified = False
    elevenModelsVerified = False
    elevenVoices: list[dict[str, str]] = []
    elevenModels: list[dict[str, str | float]] = []
    elevenMessage = (
        "API key missing; set ELEVENLABS_API_KEY."
        if not elevenReady
        else "API key is configured."
    )

    if elevenReady:
        try:
            response = httpx.get(
                f"{TTS_ELEVENLABS_BASE_URL}/voices",
                headers={"xi-api-key": elevenKey},
                timeout=httpx.Timeout(TTS_PROVIDER_STATUS_TIMEOUT_SECONDS, connect=2.0),
                follow_redirects=False,
            )

            if response.status_code == 200:
                elevenAvailable = True
                elevenVoicesVerified = True

                body = response.json()
                elevenVoices = [
                    {"voice_id": item["voice_id"], "name": item["name"]}
                    for item in body.get("voices", [])
                    if item.get("voice_id") and item.get("name")
                ]
                elevenMessage = f"Connected · {len(elevenVoices)} voices available."
                if not str(preferences.get("elevenlabs_voice_id", "")).strip():
                    elevenMessage += " Select a voice before speaking."

                modelResponse = httpx.get(
                    f"{TTS_ELEVENLABS_BASE_URL}/models",
                    headers={"xi-api-key": elevenKey},
                    timeout=httpx.Timeout(
                        TTS_PROVIDER_STATUS_TIMEOUT_SECONDS, connect=2.0
                    ),
                    follow_redirects=False,
                )
                if modelResponse.status_code == 200:
                    elevenModelsVerified = True
                    rateMap = {
                        str(model["id"]): float(model["usd_per_1k"])
                        for model in ELEVENLABS_MODELS
                    }
                    elevenModels = [
                        {
                            "id": str(model["model_id"]),
                            "name": str(model.get("name", model["model_id"])),
                            "usd_per_1k": rateMap.get(str(model["model_id"]), 0.08),
                        }
                        for model in modelResponse.json()
                        if isinstance(model, dict)
                        and model.get("model_id")
                        and model.get("can_do_text_to_speech")
                    ]

                elif modelResponse.status_code >= 400:
                    logger.warning(
                        "ElevenLabs model lookup failed (HTTP %s): %s",
                        modelResponse.status_code,
                        modelResponse.text[:4000],
                    )

                if not elevenModels:
                    elevenModels = list(ELEVENLABS_MODELS)

            else:
                logger.warning(
                    "ElevenLabs voice lookup failed (HTTP %s): %s",
                    response.status_code,
                    response.text[:4000],
                )
                if response.status_code == 401:
                    elevenMessage = (
                        "ElevenLabs rejected this API key (HTTP 401). Re-enter an active key; "
                        "a saved key can still be expired, revoked, or copied incorrectly."
                    )

                elif response.status_code == 403:
                    elevenMessage = (
                        "ElevenLabs denied this API key (HTTP 403). Check its endpoint permissions "
                        "and any IP allowlist restrictions."
                    )

                else:
                    elevenMessage = (
                        "ElevenLabs voice lookup returned "
                        f"HTTP {response.status_code}. Check the key and account access."
                    )

        except (httpx.HTTPError, ValueError, KeyError) as error:
            elevenMessage = f"Could not check ElevenLabs right now: {error}"

    providers.append(
        {
            "id": "elevenlabs",
            "name": "ElevenLabs",
            "tier": "premium",
            "available": elevenAvailable,
            "configured": elevenReady,
            "message": elevenMessage,
            "voices": elevenVoices,
            "voices_verified": elevenVoicesVerified,
            "models": elevenModels or list(ELEVENLABS_MODELS),
            "models_verified": elevenModelsVerified,
            "setup_url": TTS_ELEVENLABS_KEY_URL,
            "pricing_url": TTS_ELEVENLABS_PRICING_URL,
        }
    )

    ollamaBase = str(
        preferences.get("ollama_base_url", DEFAULT_PREFERENCES["ollama_base_url"])
    )
    ollamaReady = False
    ollamaVoices: list[str] = []
    ollamaMessage = "Ollama service unavailable."

    try:
        response = httpx.post(
            f"{ollamaBase}/api/show",
            json={"model": preferences.get("ollama_model", "phonon")},
            timeout=httpx.Timeout(TTS_PROVIDER_STATUS_TIMEOUT_SECONDS, connect=2.0),
        )

        if response.status_code == 200:
            details = response.json()
            capabilities = details.get("capabilities", [])
            ollamaReady = "speech" in capabilities
            rawVoices = details.get("model_info", {}).get(
                "voices", details.get("voices", [])
            )
            if isinstance(rawVoices, dict):
                rawVoices = list(rawVoices)
            ollamaVoices = (
                [str(voice) for voice in rawVoices]
                if isinstance(rawVoices, list)
                else ["default"]
            )
            ollamaMessage = (
                "Phonon speech model is installed."
                if ollamaReady
                else "Model found, but it does not expose speech capability."
            )

        elif response.status_code == 404:
            ollamaMessage = "Phonon model is not installed in Ollama."

    except (httpx.HTTPError, ValueError) as error:
        ollamaMessage = f"Ollama is not reachable: {error}"

    providers.append(
        {
            "id": "ollama_phonon",
            "name": "Ollama Phonon",
            "tier": "free",
            "available": ollamaReady,
            "configured": ollamaReady,
            "message": ollamaMessage,
            "voices": ollamaVoices,
            "models": ["phonon"],
            "setup_url": TTS_OLLAMA_PHONON_MODEL_URL,
            "guide_url": TTS_OLLAMA_SPEECH_GUIDE_URL,
        }
    )

    from source.speech.tts.textToSpeech import _buildCommand

    systemReady = _buildCommand("en") is not None
    providers.append(
        {
            "id": "system",
            "name": "System voice",
            "tier": "free",
            "available": systemReady,
            "configured": systemReady,
            "message": "Built-in operating system voice."
            if systemReady
            else "No system speech engine detected.",
            "voices": [],
        }
    )

    return providers


def _status(preferences: dict[str, Any], config: SpeechConfig) -> dict[str, Any]:

    usage = _usageData()
    providers = _providerAvailability(preferences)
    tier = preferences["tier"]
    cloudCap = 0 if tier == "free" else int(preferences["premium_monthly_characters"])
    elevenCharacters = int(usage["characters"].get("elevenlabs", 0))
    spend = float(usage.get("estimated_spend_usd", 0.0))
    spendCap = (
        0.0 if tier == "free" else float(preferences["premium_monthly_spend_usd"])
    )

    localCharacters = sum(
        int(usage["characters"].get(providerId, 0))
        for providerId in ("kokoro", "ollama_phonon", "system")
    )
    localCap = int(
        preferences["free_monthly_characters"]
        if tier == "free"
        else preferences["premium_monthly_local_characters"]
    )

    for provider in providers:
        used = int(usage["characters"].get(provider["id"], 0))
        provider["monthly_characters_used"] = used
        provider["monthly_characters_limit"] = (
            cloudCap if provider["id"] == "elevenlabs" else None
        )
        provider["monthly_usage_characters"] = (
            used if provider["id"] == "elevenlabs" else localCharacters
        )
        provider["monthly_usage_limit"] = (
            cloudCap if provider["id"] == "elevenlabs" else localCap
        )
        provider["limit_reached"] = (
            provider["id"] == "elevenlabs"
            and (
                tier == "free"
                or cloudCap <= used
                or (spendCap > 0 and spend >= spendCap)
            )
        ) or (
            provider["id"] in ("kokoro", "ollama_phonon")
            and localCharacters >= localCap
        )
        provider["is_current"] = provider["id"] == preferences["provider"]

    selected = next(
        (item for item in providers if item["id"] == preferences["provider"]),
        providers[-1],
    )

    return {
        "preferences": preferences,
        "providers": providers,
        "current_provider": preferences["provider"],
        "current_provider_name": selected["name"],
        "tier": tier,
        "month": usage["month"],
        "usage": {
            "characters_by_provider": usage["characters"],
            "free_monthly_character_limit": int(preferences["free_monthly_characters"]),
            "premium_monthly_character_limit": int(
                preferences["premium_monthly_characters"]
            ),
            "premium_monthly_local_character_limit": int(
                preferences["premium_monthly_local_characters"]
            ),
            "premium_monthly_spend_limit_usd": float(
                preferences["premium_monthly_spend_usd"]
            ),
            "estimated_spend_usd": round(spend, 4),
            "elevenlabs_characters_remaining": max(0, cloudCap - elevenCharacters),
            "elevenlabs_spend_remaining_usd": round(max(0.0, spendCap - spend), 4),
        },
        "fallback_order": preferences["fallbacks"] + ["system"],
        "max_characters_per_response": int(preferences["tts_max_chars"]),
    }


def getStatus(config: SpeechConfig) -> dict[str, Any]:

    return _status(getPreferences(), config)


def updateSettings(payload: dict[str, Any]) -> dict[str, Any]:

    return _status(savePreferences(payload), SpeechConfig())


def _recordUsage(provider: str, characters: int, estimatedCost: float = 0.0) -> None:

    with _STATE_LOCK:
        usage = _usageData()
        usage["characters"][provider] = (
            int(usage["characters"].get(provider, 0)) + characters
        )
        usage["estimated_spend_usd"] = round(
            float(usage.get("estimated_spend_usd", 0.0)) + estimatedCost, 6
        )
        _writeJson(USAGE_PATH, usage)


def _providerCall(
    provider: str, text: str, preferences: dict[str, Any], config: SpeechConfig
) -> bool:

    if provider == "kokoro":
        return _playKokoro(text, str(preferences["kokoro_voice"]))

    if provider == "elevenlabs":
        return _playElevenLabs(text, preferences)

    if provider == "ollama_phonon":
        if len(text) > TTS_OLLAMA_MAX_CHARS:
            raise RuntimeError(
                f"Ollama Phonon accepts up to {TTS_OLLAMA_MAX_CHARS:,} characters per request."
            )

        return _playOllama(text, preferences)

    if provider == "system":
        return _playSystem(text, config)

    raise RuntimeError("Unknown TTS provider.")


def speak(text: str, config: SpeechConfig) -> ProviderResult:

    preferences = getPreferences()
    spoken = cleanTextForSpeech(text, int(preferences["tts_max_chars"]))

    if not spoken:
        return ProviderResult(True, preferences["provider"], "No speech content.")

    tier = str(preferences["tier"])
    usage = _usageData()
    cloudCap = 0 if tier == "free" else int(preferences["premium_monthly_characters"])
    spendCap = (
        0.0 if tier == "free" else float(preferences["premium_monthly_spend_usd"])
    )
    provider = str(preferences["provider"])
    ordered = [provider, *preferences["fallbacks"]]

    if "system" not in ordered:
        ordered.append("system")

    failures: list[str] = []
    availability = _cachedProviderAvailability(preferences)
    localCharacters = sum(
        int(usage["characters"].get(providerId, 0))
        for providerId in ("kokoro", "ollama_phonon", "system")
    )
    localCap = int(
        preferences["free_monthly_characters"]
        if tier == "free"
        else preferences["premium_monthly_local_characters"]
    )

    for candidate in dict.fromkeys(ordered):
        elevenReservationMade = False

        if candidate == "elevenlabs":
            estimatedCost = _estimateElevenCost(
                len(spoken), str(preferences["elevenlabs_model"])
            )
            currentUsed = int(usage["characters"].get(candidate, 0))
            currentSpend = float(usage.get("estimated_spend_usd", 0.0))

            if tier == "free":
                failures.append(
                    "ElevenLabs is disabled on the Free tier; select Premium to enable its capped usage."
                )
                continue

            if not availability.get(candidate, {}).get("configured"):
                failures.append(
                    availability.get(candidate, {}).get(
                        "message", "ElevenLabs is not configured."
                    )
                )
                continue

            providerStatus = availability.get(candidate, {})
            selectedVoice = str(preferences.get("elevenlabs_voice_id", "")).strip()
            selectedModel = str(preferences.get("elevenlabs_model", "")).strip()

            if not selectedVoice:
                failures.append(
                    "Select an ElevenLabs voice before using the provider."
                )
                continue

            if providerStatus.get("voices_verified") and selectedVoice not in {
                str(voice.get("voice_id", ""))
                for voice in providerStatus.get("voices", [])
                if isinstance(voice, dict)
            }:
                failures.append(
                    "The selected ElevenLabs voice is no longer available; choose a voice from the refreshed list."
                )
                continue

            if providerStatus.get("models_verified") and selectedModel not in {
                str(model.get("id", ""))
                for model in providerStatus.get("models", [])
                if isinstance(model, dict)
            }:
                failures.append(
                    "The selected ElevenLabs model is not enabled for this key; choose a supported model."
                )
                continue

            if cloudCap <= 0 or currentUsed + len(spoken) > cloudCap:
                failures.append(
                    "ElevenLabs monthly character limit reached; using a local fallback."
                )
                continue

            if spendCap <= 0 or currentSpend + estimatedCost > spendCap:
                failures.append(
                    "ElevenLabs monthly spending cap reached; using a local fallback."
                )
                continue

            if not _reserveElevenUsage(
                len(spoken), str(preferences["elevenlabs_model"]), cloudCap, spendCap
            ):
                failures.append(
                    "ElevenLabs monthly cap was reached by another request; using a local fallback."
                )
                continue

            elevenReservationMade = True

        elif (
            candidate in ("kokoro", "ollama_phonon")
            and localCharacters + len(spoken) > localCap
        ):
            failures.append(
                f"{candidate} monthly local usage limit reached; using the next fallback."
            )
            continue

        elif (
            candidate == "system"
            and candidate == provider
            and localCharacters + len(spoken) > localCap
        ):
            failures.append("System voice monthly local usage limit reached.")
            continue

        elif candidate != "system" and not availability.get(candidate, {}).get(
            "available"
        ):
            failures.append(
                availability.get(candidate, {}).get(
                    "message", f"{candidate} is unavailable."
                )
            )
            continue

        try:
            if _providerCall(candidate, spoken, preferences, config):
                if candidate != "elevenlabs":
                    _recordUsage(candidate, len(spoken))

                return ProviderResult(
                    True,
                    candidate,
                    "Speech completed."
                    if candidate == provider
                    else f"Primary provider unavailable; used {candidate} fallback.",
                    fallback=candidate != provider,
                )

            failures.append(f"{candidate} could not play the generated speech.")

        except Exception as error:
            if (
                candidate == "elevenlabs"
                and elevenReservationMade
                and isinstance(error, ElevenLabsRequestError)
                and error.rollbackReservation
            ):
                _releaseElevenUsage(
                    len(spoken), str(preferences["elevenlabs_model"])
                )

            if isinstance(error, ElevenLabsRequestError) and error.responseDetail:
                logger.warning(
                    "TTS provider %s failed: %s ElevenLabs response: %s",
                    candidate,
                    error,
                    error.responseDetail,
                )

            else:
                logger.warning("TTS provider %s failed: %s", candidate, error)

            failures.append(f"{candidate}: {error}")

    return ProviderResult(
        False, provider, "Speech output failed. " + " ".join(failures[-4:])
    )


def _cachedProviderAvailability(
    preferences: dict[str, Any],
) -> dict[str, dict[str, Any]]:

    global _STATUS_CACHE

    with _STATUS_CACHE_LOCK:
        cached = _STATUS_CACHE

    if cached is None or time.monotonic() - cached[0] > 20:
        providers = _providerAvailability(preferences)
        cached = (time.monotonic(), providers)

        with _STATUS_CACHE_LOCK:
            _STATUS_CACHE = cached

    return {provider["id"]: provider for provider in cached[1]}


def speakWithProvider(text: str, config: SpeechConfig) -> ProviderResult:

    return speak(text, config)


def _reserveElevenUsage(
    characters: int, model: str, characterCap: int, spendCap: float
) -> bool:

    estimatedCost = _estimateElevenCost(characters, model)

    with _STATE_LOCK:
        usage = _usageData()
        used = int(usage["characters"].get("elevenlabs", 0))
        spend = float(usage.get("estimated_spend_usd", 0.0))

        if used + characters > characterCap or spend + estimatedCost > spendCap:
            return False

        usage["characters"]["elevenlabs"] = used + characters
        usage["estimated_spend_usd"] = round(spend + estimatedCost, 6)
        _writeJson(USAGE_PATH, usage)

    return True


def _releaseElevenUsage(characters: int, model: str) -> None:

    """Release a cloud reservation when no generation could have been billed."""

    estimatedCost = _estimateElevenCost(characters, model)

    with _STATE_LOCK:
        usage = _usageData()
        used = int(usage["characters"].get("elevenlabs", 0))
        spend = float(usage.get("estimated_spend_usd", 0.0))
        usage["characters"]["elevenlabs"] = max(0, used - characters)
        usage["estimated_spend_usd"] = round(max(0.0, spend - estimatedCost), 6)
        _writeJson(USAGE_PATH, usage)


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
