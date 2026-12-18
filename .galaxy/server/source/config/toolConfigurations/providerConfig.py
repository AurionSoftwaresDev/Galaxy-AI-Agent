import os

PROVIDER_OLLAMA_BASE_URL : str = os.getenv(
    key = "OLLAMA_BASE_URL",
    default = "http://localhost:11434",
).strip().rstrip("/") or "http://localhost:11434"

PROVIDER_OLLAMA_HEALTH_TIMEOUT_SECONDS : float = 2.0
PROVIDER_MODEL_DISCOVERY_TIMEOUT_SECONDS : float = 8.0
PROVIDER_MODEL_DISCOVERY_MAX_RESPONSE_BYTES : int = 1_000_000
PROVIDER_MODEL_DISCOVERY_MAX_MODELS : int = 500
PROVIDER_OPENAI_MODELS_WITHOUT_TEMPERATURE : frozenset[str] = frozenset(
    model.strip().casefold()
    for model in os.getenv(
        "GALAXY_OPENAI_MODELS_WITHOUT_TEMPERATURE",
        "gpt-6-luna",
    ).split(",")
    if model.strip()
)


def openaiModelSupportsTemperature(model_name : str) -> bool:
    return model_name.strip().casefold() not in PROVIDER_OPENAI_MODELS_WITHOUT_TEMPERATURE
