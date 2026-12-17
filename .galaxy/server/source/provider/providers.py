from collections.abc import Callable

from source.agent.agent import getAgent
from source.provider.llmProviders import llmProviders
from source.utils.extractProvider import extractProvider

providers : list[str] = []

functionsProvider = llmProviders()

providerFunctions : dict[str, Callable] = {}

PROVIDER_CLASS_TO_FRIENDLY : dict[str, str] = {
    "ChatGoogleGenerativeAI": "Gemini",
    "ChatOllama": "Ollama",
    "ChatMistralAI": "Mistral",
    "ChatOpenAI": "OpenAI",
}

FRIENDLY_TO_PROVIDER_CLASS : dict[str, str] = {
    "Gemini": "ChatGoogleGenerativeAI",
    "Ollama": "ChatOllama",
    "Mistral": "ChatMistralAI",
    "OpenAI": "ChatOpenAI",
}

_providerDefinitions : list[tuple[str, str, object, Callable]] = [
    (
        "Gemini",
        "ChatGoogleGenerativeAI",
        llmProviders.TemplateLLMs.geminiLLMProvider,
        functionsProvider.createGeminiLLMProvider,
    ),
    (
        "Ollama",
        "ChatOllama",
        llmProviders.TemplateLLMs.ollamaLLMProvider,
        functionsProvider.createOllamaLLMProvider,
    ),
    (
        "Mistral",
        "ChatMistralAI",
        llmProviders.TemplateLLMs.mistralLLMProvider,
        functionsProvider.createMistralLLMProvider,
    ),
    (
        "OpenAI",
        "ChatOpenAI",
        llmProviders.TemplateLLMs.openaiLLMProvider,
        functionsProvider.createOpenAILLMProvider,
    ),
]

for friendlyName, fallbackClassName, templateLLM, creatorFn in _providerDefinitions:

    if templateLLM is not None:

        providerClass, _ = extractProvider(
            agent = getAgent(),
            llmProviderModel = templateLLM
        )

    else:

        providerClass = fallbackClassName

    providers.append(providerClass)
    providerFunctions[providerClass] = creatorFn
    providerFunctions[friendlyName] = creatorFn
