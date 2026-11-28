import warnings

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mistralai import ChatMistralAI
from langchain_ollama import ChatOllama

from source.config.configs import getGeminiAPIKey, getMistralAPIKey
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
    def createGeminiLLMProvider(temperature : float = llmTemperature, model_name : str = "gemini-3.6-flash"):

        geminiLLMProvider = ChatGoogleGenerativeAI(
            model = model_name,
            api_key = getGeminiAPIKey(),
            temperature = temperature
        )

        return geminiLLMProvider
        
    # Ollama Provider
    @staticmethod
    def createOllamaLLMProvider(temperature : float = llmTemperature, model_name : str = "qwen4:8b"):

        ollamaLLMProvider = ChatOllama(
            model = model_name,
            temperature = temperature
        )  

        return ollamaLLMProvider

    # Mistral Provider IMPORTANT NOTE: Please Add Your "MISTRAL_API_KEY" In Enviorment
    @staticmethod
    def createMistralLLMProvider(temperature : float = llmTemperature, model_name : str = "mistral-small-latest"):
        mistralLLMProvider = ChatMistralAI(
            name = model_name,
            api_key = getMistralAPIKey(),
            temperature = temperature
        )

        return mistralLLMProvider

    def updateLLMProviderTemperature(self, llmProvider, newTemperature : float = llmTemperature) -> dict[str, str | bool]:

        if hasattr(llmProvider, "temperature"):

            llmProvider.temperature = newTemperature

            return {
                "Success" : True,
                "Message": "Successfully Updated The LLM Provider Temperature"
            }

        else:

            return {
                "Success": False,
                "Error": "Failed To Update New Temperature",
                "Message" : "LLM Provider Doen't Supported!"
            }

    class TemplateLLMs:
        
        geminiLLMProvider = ChatGoogleGenerativeAI(
            model = models["Gemini"][1],
            api_key = getGeminiAPIKey(),
            temperature = llmTemperature
        )
                
        # Ollama Provider
        ollamaLLMProvider = ChatOllama(
            model = models["Ollama"][0],
            temperature = llmTemperature
        )  
    
        # Mistral Provider IMPORTANT NOTE: Please Add Your "MISTRAL_API_KEY" In Enviorment
        
        mistralLLMProvider = ChatMistralAI(
            name = models["Mistral"][0],
            api_key = getMistralAPIKey(),
            temperature = llmTemperature
        )