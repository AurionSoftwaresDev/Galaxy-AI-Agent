from fastapi import Response, status

from source.provider.models import models


def getAvaliableLLMModels(response : Response) -> dict[str, list[str]]:

    response.status_code = status.HTTP_200_OK

    avaliable_models : list[str] = []

    for _model_key_, model_name in models: avaliable_models.append(model_name)

    return {
        "Avaliable Models" : avaliable_models
    }