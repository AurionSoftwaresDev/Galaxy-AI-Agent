import os

models = {
    "Gemini" : [
        # Gemini Model
        "gemini-3.5-flash",  # My Debugging Model Or gemini-3.6-flash Main Model
        "gemini-3.6-flash",
        "gemini-3.8-flash",
    ],
    "Mistral" : [
        # Mistral Model
        "mistral-small-latest",
    ],
    "Ollama" : [
        # Ollama Model
        "qwen3:8b",
    ],
    "OpenAI" : [
        model.strip()
        for model in os.getenv(
        key = "GALAXY_OPENAI_MODELS",
        default = "gpt-6-luna",
    ).split(
        ",",
    )
        if model.strip()
    ] or [
        "gpt-6-luna",
    ],
    "Groq" : [],
    "DeepSeek" : [],
}
