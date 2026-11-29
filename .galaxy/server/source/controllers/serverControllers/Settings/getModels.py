from fastapi import Response, status

from source.provider.models import models


def getAvaliableLLMModels(response : Response) -> dict[str, object]:

    response.status_code = status.HTTP_200_OK

    avaliable_models : list[str] = []

    for _provider_name_, provider_models in models.values():

        avaliable_models.extend(provider_models)

    return {
        "Avaliable Models" : avaliable_models,
        "Models By Provider" : models
    }