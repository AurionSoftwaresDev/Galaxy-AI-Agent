from fastapi import Response, status

from source.agent.agent import getLLMProviderModel, setNewAgentProvider
from source.models.serverModels.Settings.changeAgentTemperatureModel import (
    ChangeAgentTemperatureRequestModel,
)
from source.provider.llmProviders import llmProviders
from source.provider.llmTemperatures import llmTemperature


def changeAgentTemperature(request : ChangeAgentTemperatureRequestModel, response : Response) -> dict[str, float | int]:

    newTemperature : float = request.temperature

    currentModel = getLLMProviderModel()

    oldTemperature : float = getattr(currentModel, "temperature", llmTemperature)

    llmProvider : llmProviders = llmProviders()

    llmProvider.updateLLMProviderTemperature(llmProvider = currentModel, newTemperature = newTemperature)

    setNewAgentProvider(newAgentProvider = currentModel)

    response.status_code = status.HTTP_201_CREATED

    return {
        "Old Temperature" : oldTemperature,
        "New Temperature" : newTemperature
    }