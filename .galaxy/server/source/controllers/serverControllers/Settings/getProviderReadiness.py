"""Read-only provider configuration and local Ollama readiness diagnostics."""

import importlib.util
import json
from urllib.error import URLError
from urllib.request import urlopen

from fastapi import Response, status

from source.config.configs import (
    getDeepSeekAPIKey,
    getGeminiAPIKey,
    getGroqAPIKey,
    getMistralAPIKey,
    getOpenAIAPIKey,
)
from source.config.toolConfigurations.providerConfig import (
    PROVIDER_OLLAMA_BASE_URL,
    PROVIDER_OLLAMA_HEALTH_TIMEOUT_SECONDS,
)
from source.provider.models import models


def _package_available(module_name: str) -> bool:

    return importlib.util.find_spec(module_name) is not None


def _ollama_readiness() -> dict[str, object]:

    try:

        with urlopen(
            url = f"{PROVIDER_OLLAMA_BASE_URL}/api/tags",
            timeout = PROVIDER_OLLAMA_HEALTH_TIMEOUT_SECONDS,
        ) as response:

            payload = json.loads(response.read(256_000).decode("utf-8"))

        if not isinstance(payload, dict):

            raise ValueError("Ollama returned an unexpected status document.")

        available = payload.get("models", [])

        names = [
            str(object = model.get("name", ""))
            for model in available
            if isinstance(model, dict) and model.get("name")
        ]

        return {
            "configured": True,
            "reachable": True,
            "base_url": PROVIDER_OLLAMA_BASE_URL,
            "configured_models": models["Ollama"],
            "installed_models": names[:100],
            "default_model_installed": models["Ollama"][0] in names,
        }

    except (
        OSError, 
        URLError, 
        TimeoutError, 
        ValueError    
    ):

        return {
            "configured": True,
            "reachable": False,
            "base_url": PROVIDER_OLLAMA_BASE_URL,
            "configured_models": models["Ollama"],
            "installed_models": [],
            "default_model_installed": False,
        }


def getProviderReadiness(response: Response) -> dict[str, object]:

    response.status_code = status.HTTP_200_OK

    readiness = {
        "Gemini": {
            "configured": bool(getGeminiAPIKey()),
            "package_installed": _package_available(module_name = "langchain_google_genai"),
            "configured_models": models["Gemini"],
            "live_api_checked": False,
        },
        "Mistral": {
            "configured": bool(getMistralAPIKey()),
            "package_installed": _package_available(module_name = "langchain_mistralai"),
            "configured_models": models["Mistral"],
            "live_api_checked": False,
        },
        "OpenAI": {
            "configured": bool(getOpenAIAPIKey()),
            "package_installed": _package_available(module_name = "langchain_openai"),
            "configured_models": models["OpenAI"],
            "live_api_checked": False,
        },
        "Groq": {
            "configured": bool(getGroqAPIKey()),
            "package_installed": _package_available(module_name = "langchain_openai"),
            "configured_models": models["Groq"],
            "live_api_checked": False,
        },
        "DeepSeek": {
            "configured": bool(getDeepSeekAPIKey()),
            "package_installed": _package_available(module_name = "langchain_openai"),
            "configured_models": models["DeepSeek"],
            "live_api_checked": False,
        },
        "Ollama": _ollama_readiness(),
    }

    return {
        "success": True,
        "providers": readiness,
        "note": "Cloud status checks local configuration only; no provider API request is made.",
    }
