"""Shared configured and account-discovered LLM model catalog."""

from typing import Any

from fastapi import Response

from source.provider.models import models
from source.utils.logger import logger


def getProviderModelCatalog() -> tuple[
    dict[
        str,
        list[str]
    ],
    dict[
        str,
        dict[
            str,
            Any
        ]
    ]
]:
    
    """Merge configured models with models currently visible to each account."""

    catalog = {
        provider_name: list(
        provider_models,
    )
        for provider_name, provider_models in models.items()
    }
    
    statuses : dict[
        str,
        dict[
            str,
            Any
        ]
    ] = {}

    try:
        
        # Reuse the same discovery path as the desktop provider page.
        from source.controllers.serverControllers.Settings.discoverProviderModels import (
            discoverProviderModels,
        )

        discovery = discoverProviderModels(
            response = Response(),
            include_public_catalog = False,
        )
        
        discovered_statuses = discovery.get(
            "providers",
            {},
        )

        if isinstance(
            discovered_statuses,
            dict,
        ):
            
            for provider_name, raw_status in discovered_statuses.items():
                
                if not isinstance(
                    raw_status,
                    dict,
                ):
                    
                    continue

                statuses[provider_name] = raw_status
                
                available_models = raw_status.get(
                    "models",
                    [],
                )
                
                if not raw_status.get(
                    "success",
                ) or not isinstance(
                    available_models,
                    list,
                ):
                    
                    continue

                provider_models = catalog.setdefault(
                    provider_name,
                    [],
                )
                
                for item in available_models:
                    
                    model_id = item.get(
                        "id",
                    ) if isinstance(
                        item,
                        dict,
                    ) else None
                    
                    if isinstance(
                        model_id,
                        str,
                    ) and model_id and model_id not in provider_models:
                        
                        provider_models.append(
                            model_id,
                        )

    except Exception as error:
        
        logger.warning(
            f"Could not refresh account-visible LLM models for CLI; "
            f"showing configured models: {error}",
        )

    return catalog, statuses
