"""Local dashboard weather snapshot and saved location endpoints."""

import json
import os

from fastapi import HTTPException, Request

from source.config.databasePaths import DATABASES_ROOT_PATH, WEATHER_LOCATION_PATH
from source.config.toolConfigurations.systemDashboardConfig import (
    SYSTEM_DASHBOARD_ALLOWED_CLIENTS,
)
from source.models.serverModels.systemDashboardModels import (
    WeatherLocationPreferenceUpdate,
)
from source.tools.features.weatherTravel import get_weather_and_air_quality
from source.utils.logger import logger


def _require_local_client(
    request : Request,
) -> None:
    
    host = request.client.host if request.client else ""
    
    if host not in SYSTEM_DASHBOARD_ALLOWED_CLIENTS:
        
        raise HTTPException(
            status_code = 403,
            detail = "Desktop dashboard is available only locally.",
        )


async def weather_snapshot(
    request : Request,
    location : str,
) -> dict:

    _require_local_client(
        request,
    )

    place = " ".join(
        location.split(),
    )

    if not place or len(
        place,
    ) > 120:

        raise HTTPException(
            status_code = 400,
            detail = "Enter a location of 1–120 characters.",
        )

    import anyio

    try:

        return json.loads(
            await anyio.to_thread.run_sync(
                get_weather_and_air_quality,
                place,
                3,
            ),
        )

    except (ValueError, TypeError) as error:

        raise HTTPException(
            status_code = 502,
            detail = "Weather provider returned an invalid response.",
        ) from error


def weather_location_preference(
    request : Request,
) -> dict:

    _require_local_client(
        request,
    )

    if not WEATHER_LOCATION_PATH.exists():

        return {
            "success" : True,
            "location" : None,
        }

    try:

        payload = json.loads(
            WEATHER_LOCATION_PATH.read_text(
                encoding = "utf-8",
            ),
        )

        preference = WeatherLocationPreferenceUpdate.model_validate(
            payload,
        )

    except (OSError, json.JSONDecodeError, ValueError, TypeError) as error:

        logger.warning(
            "Saved weather location could not be read: %s",
            type(
                error,
            ).__name__,
        )

        return {
            "success" : False,
            "location" : None,
            "status" : "invalid_saved_location",
        }

    return {
        "success" : True,
        "location" : preference.model_dump(
            exclude_none = True,
        ),
    }


def update_weather_location_preference(
    request : Request,
    preference : WeatherLocationPreferenceUpdate,
) -> dict:

    _require_local_client(
        request,
    )

    if preference.mode == "place" and not (
        preference.query or
        ""
    ).strip():

        raise HTTPException(
            status_code = 422,
            detail = "A city or place is required.",
        )

    if preference.mode == "device" and (
        preference.latitude is None or
        preference.longitude is None
    ):

        raise HTTPException(
            status_code = 422,
            detail = "Device coordinates are required.",
        )

    payload = preference.model_dump(
        exclude_none = True,
    )

    temporary_path = WEATHER_LOCATION_PATH.with_name(
        f"{WEATHER_LOCATION_PATH.name}.{os.getpid()}.tmp",
    )

    try:

        DATABASES_ROOT_PATH.mkdir(
            parents = True,
            exist_ok = True,
        )

        temporary_path.write_text(
            json.dumps(
                payload,
                ensure_ascii = False,
                indent = 2,
            ),
            encoding = "utf-8",
        )

        temporary_path.replace(
            WEATHER_LOCATION_PATH,
        )

    except OSError as error:

        try:

            temporary_path.unlink(
                missing_ok = True,
            )

        except OSError:

            pass

        logger.exception(
            "Could not save the weather location preference",
        )

        raise HTTPException(
            status_code = 500,
            detail = "Could not save the weather location on the backend.",
        ) from error

    return {
        "success" : True,
        "location" : payload,
    }
