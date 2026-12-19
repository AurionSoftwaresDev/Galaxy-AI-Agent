import threading

from source.agent.createNewAgent import createNewAgent
from source.config.configs import getGeminiAPIKey, getMistralAPIKey, getOpenAIAPIKey
from source.provider.llmProviders import llmProviders
from source.provider.llmTemperatures import llmTemperature
from source.provider.models import models
from source.utils.extractProvider import extractProvider

_agentLock : threading.RLock = threading.RLock()

_CLASS_TO_FRIENDLY_PROVIDER : dict[str, str] = {
    "ChatGoogleGenerativeAI": "Gemini",
    "ChatOllama": "Ollama",
    "ChatMistralAI": "Mistral",
    "GroqChatOpenAI": "Groq",
    "DeepSeekChatOpenAI": "DeepSeek",
}


def _createInitialProvider():

    if getGeminiAPIKey():

        return llmProviders.createGeminiLLMProvider(model_name = "gemini-3.8-flash")

    if getMistralAPIKey():

        return llmProviders.createMistralLLMProvider(model_name = models["Mistral"][0])

    if getOpenAIAPIKey():

        return llmProviders.createOpenAILLMProvider(model_name = models["OpenAI"][0])

    return llmProviders.createOllamaLLMProvider(model_name = models["Ollama"][0])


### LLM Provider Model ###
provider = llmProviders()

llmProviderModel = _createInitialProvider()

### Creating AI Agent Use LLM Model 'llmProviderModel' Variable ###
agent = createNewAgent(llmProviderModel = llmProviderModel)


def getAgent():

    with _agentLock:

        return agent


def getLLMProviderModel():

    with _agentLock:

        return llmProviderModel


def getCurrentProviderAndModel() -> tuple[str, str, str]:

    with _agentLock:

        providerClassName, modelName = extractProvider(
            agent = agent,
            llmProviderModel = llmProviderModel
        )

        friendlyName = _CLASS_TO_FRIENDLY_PROVIDER.get(
            providerClassName,
            providerClassName
        )

        return (friendlyName, providerClassName, modelName)


def setNewAgent(newAgent) -> None:

    global agent

    with _agentLock:

        agent = newAgent


def setNewAgentProvider(newAgentProvider) -> None:

    global llmProviderModel

    with _agentLock:

        llmProviderModel = newAgentProvider

        new_agent = createNewAgent(llmProviderModel = newAgentProvider)

        setNewAgent(newAgent = new_agent)


def switchAgentModel(
    provider_name : str,
    model_name : str | None = None,
    temperature : float | None = None
) -> tuple[str, str]:

    with _agentLock:

        currentTemperature = getattr(llmProviderModel, "temperature", llmTemperature)

        targetTemperature = (
            temperature
            if temperature is not None
            else (
                currentTemperature
                if currentTemperature is not None
                else llmTemperature
            )
        )

        newProvider = llmProviders.createLLMProvider(
            provider_name = provider_name,
            model_name = model_name,
            temperature = targetTemperature
        )

        setNewAgentProvider(newAgentProvider = newProvider)

        friendlyName, _, activeModelName = getCurrentProviderAndModel()

        return (friendlyName, activeModelName)
