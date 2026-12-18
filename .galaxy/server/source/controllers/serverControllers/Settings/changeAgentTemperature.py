from fastapi import Response, status

from source.agent.agent import getLLMProviderModel, setNewAgentProvider
from source.models.serverModels.Settings.changeAgentTemperatureModel import (
    ChangeAgentTemperatureRequestModel,
)
from source.provider.llmProviders import llmProviders
from source.provider.llmTemperatures import llmTemperature


def changeAgentTemperature(request : ChangeAgentTemperatureRequestModel,
                           response : Response) -> dict[str,
                                                       float | int | str | bool]:

    newTemperature : float = request.temperature

    currentModel = getLLMProviderModel()

    oldTemperature : float = getattr(currentModel, "temperature", llmTemperature)

    llmProvider : llmProviders = llmProviders()

    update_result = llmProvider.updateLLMProviderTemperature(
        llmProvider = currentModel,
        newTemperature = newTemperature,
    )

    if not update_result.get("Success"):

        response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY

        return update_result

    setNewAgentProvider(newAgentProvider = currentModel)

    response.status_code = status.HTTP_201_CREATED

    return {"Old Temperature" : oldTemperature, "New Temperature" : newTemperature}
