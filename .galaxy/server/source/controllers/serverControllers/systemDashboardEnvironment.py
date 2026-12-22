"""Local dashboard environment status and credential management endpoints."""

import os

from dotenv import dotenv_values, set_key
from fastapi import HTTPException, Request

from source.config.toolConfigurations.systemDashboardConfig import (
    SYSTEM_DASHBOARD_ALLOWED_CLIENTS,
    SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS,
    SYSTEM_DASHBOARD_ENV_FILE,
    SYSTEM_DASHBOARD_ENV_SECTIONS,
    SYSTEM_DASHBOARD_SECRET_ENV_KEYS,
)
from source.models.serverModels.systemDashboardModels import (
    EnvironmentValueRequest,
    EnvironmentValueUpdate,
)


def _require_local_client(
    request : Request,
) -> None:
    
    host = request.client.host if request.client else ""
    
    if host not in SYSTEM_DASHBOARD_ALLOWED_CLIENTS:
        
        raise HTTPException(
            status_code = 403,
            detail = "Desktop dashboard is available only locally.",
        )


def environment_status(
    request : Request,
) -> dict:

    _require_local_client(
        request,
    )

    # Refresh presence from the active runtime .env without returning secrets.
    file_values = dotenv_values(
        str(
            SYSTEM_DASHBOARD_ENV_FILE,
        ),
    )

    return {
        "restart_required_after_update" : True,
        "groups" : [{
            "name" : label,
            "items" : [{
                "name" : key,
                "configured" : bool(
                    str(
                        os.getenv(
                            key,
                        ) or file_values.get(
                            key,
                        ) or "",
                    ).strip(),
                ),
                "secret" : key in SYSTEM_DASHBOARD_SECRET_ENV_KEYS,
            } for key in keys],
        } for label, keys in SYSTEM_DASHBOARD_ENV_SECTIONS.values()],
    }


def update_environment_value(
    payload : EnvironmentValueUpdate,
    request : Request,
) -> dict:

    _require_local_client(
        request,
    )

    if payload.name not in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS:

        raise HTTPException(
            status_code = 400,
            detail = "This environment setting is not editable here.",
        )

    value = payload.value

    if any(ord(
        character,
    ) < 32 and character not in "\t" for character in value):

        raise HTTPException(
            status_code = 400,
            detail = "Environment values cannot contain control characters.",
        )

    if payload.name in SYSTEM_DASHBOARD_SECRET_ENV_KEYS and not value.strip():

        raise HTTPException(
            status_code = 400,
            detail = "Secret values cannot be blank.",
        )

    try:

        SYSTEM_DASHBOARD_ENV_FILE.parent.mkdir(
            parents = True,
            exist_ok = True,
        )

        set_key(
            str(
                SYSTEM_DASHBOARD_ENV_FILE,
            ),
            payload.name,
            value,
            quote_mode = "always",
        )

        os.environ[payload.name] = value

    except (OSError, UnicodeError) as error:

        raise HTTPException(
            status_code = 500,
            detail = "Could not save the environment setting.",
        ) from error

    return {
        "success" : True,
        "name" : payload.name,
        "configured" : bool(
            value.strip(),
        ),
        "restart_required" : True,
        "value_returned" : False,
    }


def reveal_environment_value(
    payload : EnvironmentValueRequest,
    request : Request,
) -> dict:
    
    _require_local_client(
        request,
    )
    
    if payload.name not in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS:
        
        raise HTTPException(
            status_code = 400,
            detail = "Unknown environment setting.",
        )
    
    values = dotenv_values(
        str(
            SYSTEM_DASHBOARD_ENV_FILE,
        ),
    )
    
    value = str(
        os.getenv(
            payload.name,
        ) or values.get(
            payload.name,
        ) or "",
    )
    
    return {
        "name" : payload.name,
        "value" : value,
        "configured" : bool(
            value.strip(),
        ),
    }


def remove_environment_value(
    payload : EnvironmentValueRequest,
    request : Request,
) -> dict:
    
    _require_local_client(
        request,
    )
    
    if payload.name not in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS:
        
        raise HTTPException(
            status_code = 400,
            detail = "Unknown environment setting.",
        )
    
    try:
        
        values = dotenv_values(
            str(
                SYSTEM_DASHBOARD_ENV_FILE,
            ),
        )
        
        values.pop(
            payload.name,
            None,
        )
        
        SYSTEM_DASHBOARD_ENV_FILE.write_text(
            "".join(f'{key}="{value}"\n' for key, value in values.items() if value is not None),
            encoding = "utf-8",
        )
        
        os.environ.pop(
            payload.name,
            None,
        )
    
    except OSError as error:
        
        raise HTTPException(
            status_code = 500,
            detail = "Could not remove the environment setting.",
        ) from error
    
    return {
        "success" : True,
        "name" : payload.name,
        "configured" : False,
        "restart_required" : True,
    }
