"""Discover account-visible provider model IDs without changing active settings."""

import json
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import Response, status

from source.config.configs import (
    getDeepSeekAPIKey,
    getGeminiAPIKey,
    getGroqAPIKey,
    getMistralAPIKey,
    getOpenAIAPIKey,
)
from source.config.serviceUrls import (
    DEEPSEEK_MODELS_API_URL,
    GEMINI_MODELS_API_URL,
    GROQ_MODELS_API_URL,
    MISTRAL_MODELS_API_URL,
    OPENAI_MODELS_API_URL,
)
from source.config.toolConfigurations.providerConfig import (
    PROVIDER_MODEL_DISCOVERY_MAX_MODELS,
    PROVIDER_MODEL_DISCOVERY_MAX_RESPONSE_BYTES,
    PROVIDER_MODEL_DISCOVERY_TIMEOUT_SECONDS,
    PROVIDER_OLLAMA_BASE_URL,
)


def _get_json(
    url : str,
    headers : dict[
        str,
        str
    ],
) -> dict:

    request = Request(
        url,
        headers = headers,
        method = "GET",
    )

    with urlopen(
        request,
        timeout = PROVIDER_MODEL_DISCOVERY_TIMEOUT_SECONDS,
    ) as response:

        raw = response.read(
            PROVIDER_MODEL_DISCOVERY_MAX_RESPONSE_BYTES + 1,
        )

    if len(
        raw,
    ) > PROVIDER_MODEL_DISCOVERY_MAX_RESPONSE_BYTES:

        raise ValueError(
            "Provider model list exceeded the response size limit.",
        )

    payload = json.loads(
        s = raw.decode(
            "utf-8",
        ),
    )

    if not isinstance(
        payload,
        dict,
    ):

        raise ValueError(
            "Provider returned an unexpected model-list response.",
        )

    return payload


def _model_status(
    callable_,
):

    try:

        return {
            "success" : True,
            "models" : callable_()[:PROVIDER_MODEL_DISCOVERY_MAX_MODELS],
        }

    except HTTPError as exception:

        return {
            "success" : False,
            "status" : "provider_http_error",
            "http_status" : exception.code,
        }

    except (URLError, TimeoutError, OSError):

        return {
            "success" : False,
            "status" : "connection_error",
        }

    except (ValueError, json.JSONDecodeError):
        return {
            "success" : False,
            "status" : "invalid_provider_response",
        }


def _gemini_models() -> list[dict[
    str,
    str
]]:

    payload = _get_json(
        GEMINI_MODELS_API_URL,
        {
            "x-goog-api-key" : getGeminiAPIKey() or "",
        },
    )

    result = []

    for item in payload.get(
        "models",
        [],
    ):

        if not isinstance(
            item,
            dict,
        ):

            continue

        methods = item.get(
            "supportedGenerationMethods",
            [],
        )

        name = item.get(
            "name",
        )

        if isinstance(
            name,
            str,
        ) and "generateContent" in methods:

            result.append(
                {
                    "id" : name.removeprefix(
                        "models/",
                    ),
                    "display_name" : str(
                        item.get(
                            "displayName",
                            "",
                        ),
                    )[:200],
                },
            )

    return result


def _openai_models() -> list[dict[
    str,
    str
]]:

    payload = _get_json(
        OPENAI_MODELS_API_URL,
        {
            "Authorization" : f"Bearer {getOpenAIAPIKey()}",
        },
    )

    return [{
        "id" : item["id"],
    } for item in payload.get(
        "data",
        [],
    )
            if isinstance(
        item,
        dict,
    ) and isinstance(
        item.get(
            "id",
        ),
        str,
    )]


def _compatible_models(
    url : str,
    key : str | None,
) -> list[dict[
    str,
    str
]]:

    payload = _get_json(
        url,
        {
            "Authorization" : f"Bearer {key or ''}",
        },
    )

    return [{
        "id" : item["id"],
    } for item in payload.get(
        "data",
        [],
    )
            if isinstance(
        item,
        dict,
    ) and isinstance(
        item.get(
            "id",
        ),
        str,
    )]


def _mistral_models() -> list[dict[
    str,
    str
]]:

    payload = _get_json(
        MISTRAL_MODELS_API_URL,
        {
            "Authorization" : f"Bearer {getMistralAPIKey()}",
        },
    )

    result = []

    for item in payload.get(
        "data",
        [],
    ):

        if not isinstance(
            item,
            dict,
        ) or not isinstance(
            item.get(
                "id",
            ),
            str,
        ):

            continue

        capabilities = item.get(
            "capabilities",
        )

        if not isinstance(
            capabilities,
            dict,
        ) or capabilities.get(
            "completion_chat",
            True,
        ):

            result.append(
                {
                    "id" : item["id"],
                },
            )

    return result


def _ollama_models() -> list[dict[
    str,
    str
]]:

    payload = _get_json(
        f"{PROVIDER_OLLAMA_BASE_URL}/api/tags",
        {},
    )

    return [{
        "id" : item["name"],
    } for item in payload.get(
        "models",
        [],
    )
            if isinstance(
        item,
        dict,
    ) and isinstance(
        item.get(
            "name",
        ),
        str,
    )]


def _provider_discovery_tasks() -> dict[
    str,
    object
]:

    return {
        "Gemini" : (lambda: _model_status(
            callable_ = _gemini_models,
        ) if getGeminiAPIKey() else {
            "success" : False,
            "status" : "not_configured",
        }),
        "Mistral" : (lambda: _model_status(
            callable_ = _mistral_models,
        ) if getMistralAPIKey() else {
            "success" : False,
            "status" : "not_configured",
        }),
        "OpenAI" : (lambda: _model_status(
            callable_ = _openai_models,
        ) if getOpenAIAPIKey() else {
            "success" : False,
            "status" : "not_configured",
        }),
        "Groq" : lambda: _model_status(
            callable_ = lambda: _compatible_models(
                url = GROQ_MODELS_API_URL,
                key = getGroqAPIKey(),
            ),
        )
        if getGroqAPIKey() else {
            "success" : False,
            "status" : "not_configured",
        },
        "DeepSeek" : lambda: _model_status(
            callable_ = lambda: _compatible_models(
                url = DEEPSEEK_MODELS_API_URL,
                key = getDeepSeekAPIKey(),
            ),
        )
        if getDeepSeekAPIKey() else {
            "success" : False,
            "status" : "not_configured",
        },
        "Ollama" : lambda: _model_status(
            _ollama_models,
        ),
    }


def discoverProviderModelIds(
    provider_name : str,
) -> list[str]:
    """Return account-visible chat model IDs for one supported provider."""

    task = _provider_discovery_tasks().get(
        provider_name,
    )

    if task is None:

        return []

    result = task()

    if not result.get(
        "success",
    ):

        return []

    return [
        item["id"] for item in result.get(
        "models",
        [],
    )
        if isinstance(
        item,
        dict,
    ) and isinstance(
        item.get(
            "id",
        ),
        str,
    )
    ]


def isProviderModelAvailable(
    provider_name : str,
    model_name : str,
    configured_models : list[str],
) -> bool:
    """Allow configured IDs or IDs currently visible to that provider account."""

    if model_name in configured_models:

        return True

    return model_name in discoverProviderModelIds(
        provider_name,
    )


def discoverProviderModels(
    response : Response,
) -> dict[
    str,
    object
]:

    response.status_code = status.HTTP_200_OK

    tasks = _provider_discovery_tasks()

    with ThreadPoolExecutor(
        max_workers = len(
            tasks,
        ),
    ) as executor:

        futures = {provider_name: executor.submit(
            task,
        ) for provider_name, task in tasks.items()}

        provider_models = {
            provider_name: future.result()
            for provider_name, future in futures.items()
        }

    from source.agent.agent import getCurrentProviderAndModel
    from source.provider.models import models

    active_provider, _, active_model = getCurrentProviderAndModel()

    return {
        "success" : True,
        "providers" : provider_models,
        "configured_models" : models,
        "active_provider" : active_provider,
        "active_model" : active_model,
        "note" : "This read-only query does not change the active provider or persist new selectable models. Model visibility does not guarantee tool-call compatibility.",
    }
