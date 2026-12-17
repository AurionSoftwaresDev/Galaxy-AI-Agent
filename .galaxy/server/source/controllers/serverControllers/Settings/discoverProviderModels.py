"""Discover account-visible provider model IDs without changing active settings."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import Response, status

from source.config.configs import getGeminiAPIKey, getMistralAPIKey, getOpenAIAPIKey
from source.config.serviceUrls import (
    GEMINI_MODELS_API_URL,
    MISTRAL_MODELS_API_URL,
    OPENAI_MODELS_API_URL,
)
from source.config.toolConfigurations.providerConfig import (
    PROVIDER_MODEL_DISCOVERY_MAX_MODELS,
    PROVIDER_MODEL_DISCOVERY_MAX_RESPONSE_BYTES,
    PROVIDER_MODEL_DISCOVERY_TIMEOUT_SECONDS,
    PROVIDER_OLLAMA_BASE_URL,
)


def _get_json(url : str, headers : dict[str, str]) -> dict:
    request = Request(url, headers=headers, method="GET")
    with urlopen(request, timeout=PROVIDER_MODEL_DISCOVERY_TIMEOUT_SECONDS) as response:
        raw = response.read(PROVIDER_MODEL_DISCOVERY_MAX_RESPONSE_BYTES + 1)
    if len(raw) > PROVIDER_MODEL_DISCOVERY_MAX_RESPONSE_BYTES:
        raise ValueError("Provider model list exceeded the response size limit.")
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Provider returned an unexpected model-list response.")
    return payload


def _model_status(callable_):
    try:
        return {"success": True, "models": callable_()[:PROVIDER_MODEL_DISCOVERY_MAX_MODELS]}
    except HTTPError as exception:
        return {"success": False, "status": "provider_http_error", "http_status": exception.code}
    except (URLError, TimeoutError, OSError):
        return {"success": False, "status": "connection_error"}
    except (ValueError, json.JSONDecodeError):
        return {"success": False, "status": "invalid_provider_response"}


def _gemini_models() -> list[dict[str, str]]:
    payload = _get_json(GEMINI_MODELS_API_URL, {"x-goog-api-key": getGeminiAPIKey() or ""})
    result = []
    for item in payload.get("models", []):
        if not isinstance(item, dict):
            continue
        methods = item.get("supportedGenerationMethods", [])
        name = item.get("name")
        if isinstance(name, str) and "generateContent" in methods:
            result.append({"id": name.removeprefix("models/"), "display_name": str(item.get("displayName", ""))[:200]})
    return result


def _openai_models() -> list[dict[str, str]]:
    payload = _get_json(OPENAI_MODELS_API_URL, {"Authorization": f"Bearer {getOpenAIAPIKey()}"})
    return [
        {"id": item["id"]}
        for item in payload.get("data", [])
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    ]


def _mistral_models() -> list[dict[str, str]]:
    payload = _get_json(MISTRAL_MODELS_API_URL, {"Authorization": f"Bearer {getMistralAPIKey()}"})
    result = []
    for item in payload.get("data", []):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        capabilities = item.get("capabilities")
        if not isinstance(capabilities, dict) or capabilities.get("completion_chat", True):
            result.append({"id": item["id"]})
    return result


def _ollama_models() -> list[dict[str, str]]:
    payload = _get_json(f"{PROVIDER_OLLAMA_BASE_URL}/api/tags", {})
    return [
        {"id": item["name"]}
        for item in payload.get("models", [])
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    ]


def discoverProviderModels(response : Response) -> dict[str, object]:
    response.status_code = status.HTTP_200_OK
    providers = {
        "Gemini": _model_status(_gemini_models) if getGeminiAPIKey() else {"success": False, "status": "not_configured"},
        "Mistral": _model_status(_mistral_models) if getMistralAPIKey() else {"success": False, "status": "not_configured"},
        "OpenAI": _model_status(_openai_models) if getOpenAIAPIKey() else {"success": False, "status": "not_configured"},
        "Ollama": _model_status(_ollama_models),
    }
    return {
        "success": True,
        "providers": providers,
        "note": "This read-only query does not change selectable models or the active provider. Model visibility does not guarantee tool-call compatibility.",
    }
