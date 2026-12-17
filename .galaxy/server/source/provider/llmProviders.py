import warnings

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mistralai import ChatMistralAI
from langchain_ollama import ChatOllama

from source.config.configs import getGeminiAPIKey, getMistralAPIKey, getOpenAIAPIKey
from source.config.toolConfigurations.providerConfig import PROVIDER_OLLAMA_BASE_URL
from source.provider.llmTemperatures import llmTemperature
from source.provider.models import models

warnings.filterwarnings(
    action = "ignore",
    message = "Model .* uses fixed sampling defaults.*",
    category = UserWarning
)


# All LLM Providers
class llmProviders:

    # Gemini Provider IMPORTANT NOTE: Please Add Your "GOOGLE_API_KEY" In Enviorment
    @staticmethod
    def createGeminiLLMProvider(
        temperature : float = llmTemperature,
        model_name : str = "gemini-3.6-flash"
    ):

        geminiLLMProvider = ChatGoogleGenerativeAI(
            model = model_name,
            api_key = getGeminiAPIKey(),
            temperature = temperature
        )

        return geminiLLMProvider

    # Ollama Provider
    @staticmethod
    def createOllamaLLMProvider(temperature : float = llmTemperature, model_name : str = "qwen3:8b"):

        ollamaLLMProvider = ChatOllama(
            model=model_name,
            temperature=temperature,
            base_url=PROVIDER_OLLAMA_BASE_URL,
        )

        return ollamaLLMProvider

    # Mistral Provider IMPORTANT NOTE: Please Add Your "MISTRAL_API_KEY" In Enviorment
    @staticmethod
    def createMistralLLMProvider(
        temperature : float = llmTemperature,
        model_name : str = "mistral-small-latest"
    ):
        
        mistralLLMProvider = ChatMistralAI(
            model = model_name,
            api_key = getMistralAPIKey(),
            temperature = temperature
        )

        return mistralLLMProvider

    @staticmethod
    def createOpenAILLMProvider(temperature : float = llmTemperature, model_name : str | None = None):
        
        api_key = getOpenAIAPIKey()
        
        if not api_key:
            
            raise ValueError("OPENAI_API_KEY is required to use the OpenAI provider.")
        
        try:
            
            from langchain_openai import ChatOpenAI
        
        except ImportError as error:
            
            raise RuntimeError(
                "OpenAI support is missing. Install the backend requirements and restart Galaxy."
            ) from error
        
        selected_model = model_name or models["OpenAI"][0]
        
        return ChatOpenAI(model = selected_model, api_key = api_key, temperature = temperature)

    @staticmethod
    def createLLMProvider(
        provider_name : str,
        model_name : str | None = None,
        temperature : float = llmTemperature
    ):

        normalizedProvider = provider_name.strip().lower()

        if normalizedProvider in ("gemini", "chatgooglegenerativeai"):

            selectedModel = model_name or models["Gemini"][0]

            return llmProviders.createGeminiLLMProvider(
                temperature = temperature,
                model_name = selectedModel
            )

        if normalizedProvider in ("ollama", "chatollama"):

            selectedModel = model_name or models["Ollama"][0]

            return llmProviders.createOllamaLLMProvider(
                temperature = temperature,
                model_name = selectedModel
            )

        if normalizedProvider in ("mistral", "chatmistralai"):

            selectedModel = model_name or models["Mistral"][0]

            return llmProviders.createMistralLLMProvider(
                temperature = temperature,
                model_name = selectedModel
            )

        if normalizedProvider in ("openai", "chatopenai"):
            
            return llmProviders.createOpenAILLMProvider(
                temperature = temperature,
                model_name = model_name,
            )

        raise ValueError(f"Unsupported LLM provider: {provider_name}")

    def updateLLMProviderTemperature(self,
                                     llmProvider,
                                     newTemperature : float = llmTemperature) -> dict[str,
                                                                                     str | bool]:

        if hasattr(llmProvider, "temperature"):

            llmProvider.temperature = newTemperature

            return {"Success" : True, "Message" : "Successfully Updated The LLM Provider Temperature"}

        else:

            return {
                "Success" : False,
                "Error" : "Failed To Update New Temperature",
                "Message" : "LLM Provider Doen't Supported!"
            }

    class TemplateLLMs:

        try:
            
            geminiLLMProvider = (
                ChatGoogleGenerativeAI(
                    model = models["Gemini"][1],
                    api_key = getGeminiAPIKey(),
                    temperature = llmTemperature
                ) if getGeminiAPIKey() else None
            )
        
        except Exception:
            
            geminiLLMProvider = None

        try:
            
            # Ollama Provider
            ollamaLLMProvider = ChatOllama(
                model=models["Ollama"][0],
                temperature=llmTemperature,
                base_url=PROVIDER_OLLAMA_BASE_URL,
            )
        
        except Exception:
            
            ollamaLLMProvider = None

        # Mistral Provider IMPORTANT NOTE: Please Add Your "MISTRAL_API_KEY" In Enviorment
        try:
            
            mistralLLMProvider = (
                ChatMistralAI(
                    model = models["Mistral"][0],
                    api_key = getMistralAPIKey(),
                    temperature = llmTemperature
                ) if getMistralAPIKey() else None
            )
        
        except Exception:
            
            mistralLLMProvider = None

        try:
            
            from langchain_openai import ChatOpenAI

            openaiLLMProvider = (
                ChatOpenAI(
                    model = models["OpenAI"][0],
                    api_key = getOpenAIAPIKey(),
                    temperature = llmTemperature,
                )
                if getOpenAIAPIKey() else None
            )
        
        except Exception:
            
            openaiLLMProvider = None
