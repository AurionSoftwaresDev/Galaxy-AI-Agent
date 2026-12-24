"""Encrypted local credential management endpoints."""

import os

from dotenv import dotenv_values
from fastapi import HTTPException, Request

from source.config.toolConfigurations.systemDashboardConfig import (
    SYSTEM_DASHBOARD_ALLOWED_CLIENTS,
    SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS,
    SYSTEM_DASHBOARD_ENV_FILE,
    SYSTEM_DASHBOARD_ENV_SECTIONS,
    SYSTEM_DASHBOARD_SECRET_ENV_KEYS,
)
from source.models.serverModels.systemDashboardModels import (
    CredentialMigrationRequest,
    EnvironmentValueRequest,
    EnvironmentValueUpdate,
)
from source.security.credentialStore import (
    decrypt_transport,
    encrypt_transport,
    encrypted_names,
    get_credential,
    legacy_env_values,
    remove_credential,
    set_credential,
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

    file_values = dotenv_values(
        str(
            SYSTEM_DASHBOARD_ENV_FILE,
        ),
    )

    return {
        "restart_required_after_update" : True,
        "legacy_plaintext_present" : any(key in file_values and bool(
            str(
                file_values[key] or "",
            ).strip(),
        )
            for key in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS),
        "groups" : [{
            "name" : label,
            "items" : [{
                "name" : key,
                "configured" : bool(
                    str(
                        get_credential(
                            key,
                        ) or os.getenv(
                            key,
                        ) or file_values.get(
                            key,
                        )
                        or "",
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

    value = decrypt_transport(
        {
            "nonce" : payload.nonce,
            "ciphertext" : payload.ciphertext,
        },
        "request",
    )

    if value.get(
        "name",
    ) != payload.name or not isinstance(
        value.get(
            "value",
        ),
        str,
    ):

        raise HTTPException(
            status_code = 400,
            detail = "Credential payload does not match its setting.",
        )

    secret = value["value"]

    if any(ord(
        character,
    ) < 32 and character not in "\t" for character in secret):

        raise HTTPException(
            status_code = 400,
            detail = "Environment values cannot contain control characters.",
        )

    if payload.name in SYSTEM_DASHBOARD_SECRET_ENV_KEYS and not secret.strip():

        raise HTTPException(
            status_code = 400,
            detail = "Secret values cannot be blank.",
        )

    try:

        set_credential(
            payload.name,
            secret,
        )

        os.environ[payload.name] = secret

    except (OSError, UnicodeError) as error:

        raise HTTPException(
            status_code = 500,
            detail = "Could not save the encrypted credential.",
        ) from error

    return {
        "success" : True,
        "name" : payload.name,
        "configured" : bool(
            secret.strip(),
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
        get_credential(
            payload.name,
        ) or os.getenv(
            payload.name,
        ) or values.get(
            payload.name,
        ) or "",
    )

    return encrypt_transport(
        {
            "name" : payload.name,
            "value" : value,
            "configured" : bool(
                value.strip(),
            ),
        },
        "response",
    )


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

        remove_credential(
            payload.name,
        )

        # Do not remove or rewrite a legacy .env value without separate consent.
        legacy = dotenv_values(
            str(
                SYSTEM_DASHBOARD_ENV_FILE,
            ),
        ).get(
            payload.name,
        )

        if legacy is None:

            os.environ.pop(
                payload.name,
                None,
            )

        else:

            os.environ[payload.name] = str(
                legacy,
            )

    except OSError as error:

        raise HTTPException(
            status_code = 500,
            detail = "Could not remove the encrypted credential.",
        ) from error

    return {
        "success" : True,
        "name" : payload.name,
        "configured" : bool(
            str(
                legacy or "",
            ).strip(),
        ),
        "legacy_value_preserved" : legacy is not None,
        "restart_required" : True,
    }


def migrate_legacy_credentials(
    payload : CredentialMigrationRequest,
    request : Request,
) -> dict:

    _require_local_client(
        request,
    )

    if not payload.confirmed:

        raise HTTPException(
            status_code = 400,
            detail = "Explicit migration confirmation is required.",
        )

    legacy = legacy_env_values(
        SYSTEM_DASHBOARD_ENV_FILE,
        set(
            SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS,
        ),
    )

    stored = encrypted_names()

    migrated = 0

    for name, value in legacy.items():

        if name not in stored:

            set_credential(
                name,
                value,
            )

            os.environ[name] = value

            migrated += 1

    return {
        "success" : True,
        "migrated" : migrated,
        "legacy_file_preserved" : True,
    }
