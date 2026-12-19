from fastapi import Response, status

from source.provider.providers import PROVIDER_CLASS_TO_FRIENDLY, providers


def getAvaliabeProviders(response: Response) -> dict[str, list[str]]:

    response.status_code = status.HTTP_200_OK
    friendly_providers = list(
        dict.fromkeys(
            PROVIDER_CLASS_TO_FRIENDLY.get(provider, provider) for provider in providers
        )
    )

    return {
        "Avaliable Providers": friendly_providers,
    }
