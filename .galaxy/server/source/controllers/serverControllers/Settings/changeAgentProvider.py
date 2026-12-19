from fastapi import Response, status

from source.agent.agent import getCurrentProviderAndModel, switchAgentModel
from source.controllers.serverControllers.Settings.discoverProviderModels import (
    isProviderModelAvailable,
)
from source.models.serverModels.Settings.changeAgentProviderModel import (
    ChangeAgentProviderModel,
)
from source.provider.models import models
from source.provider.providers import PROVIDER_CLASS_TO_FRIENDLY, providers


def changeAgentProvider(request : ChangeAgentProviderModel, response : Response) -> dict[str, object]:

    oldProvider, oldProviderClass, oldModel = getCurrentProviderAndModel()

    requestedProvider = request.provider.strip()
    requestedModel = request.model.strip() if request.model else None

    friendlyProvider = PROVIDER_CLASS_TO_FRIENDLY.get(
        requestedProvider,
        requestedProvider
    )

    matchedFriendlyProvider = next(
        (name for name in models.keys() if name.lower() == friendlyProvider.lower()),
        None
    )

    if matchedFriendlyProvider is None:

        response.status_code = status.HTTP_404_NOT_FOUND

        return {
            "Success": False,
            "Error": f"Your '{ request.provider }' Provider Does Not Supported",
            "Supported Providers": list(models.keys()) + providers
        }

    supportedModelsForProvider = models.get(matchedFriendlyProvider, [])

    if requestedModel is not None and not isProviderModelAvailable(
        matchedFriendlyProvider,
        requestedModel,
        supportedModelsForProvider,
    ):

        response.status_code = status.HTTP_404_NOT_FOUND

        return {
            "Success": False,
            "Error": f"Model '{ requestedModel }' is not supported for '{ matchedFriendlyProvider }'",
            "Supported Models": supportedModelsForProvider
        }

    try:

        newProvider, newModel = switchAgentModel(
            provider_name = matchedFriendlyProvider,
            model_name = requestedModel
        )

    except Exception as error:

        response.status_code = status.HTTP_400_BAD_REQUEST

        return {
            "Success": False,
            "Error": f"Failed to switch model: { error }"
        }

    response.status_code = status.HTTP_200_OK

    return {
        "Success": True,
        "Old Provider": oldProvider,
        "Old Provider Class": oldProviderClass,
        "Old Model": oldModel,
        "New Provider": newProvider,
        "New Model": newModel
    }
