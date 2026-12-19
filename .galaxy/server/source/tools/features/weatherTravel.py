"""Bounded public weather, forecast, and air-quality lookups."""

import json
import re
from concurrent.futures import ThreadPoolExecutor

import httpx

from source.config.toolConfigurations.weatherTravelConfig import (
    OPEN_METEO_AIR_QUALITY_URL,
    OPEN_METEO_FORECAST_URL,
    OPEN_METEO_GEOCODING_URL,
    OSRM_ROUTE_URL,
    ROUTE_MAX_LOCATION_CHARACTERS,
    TOMTOM_TRAFFIC_API_KEY,
    TOMTOM_TRAFFIC_FLOW_URL,
    TRAFFIC_MAX_LOCATION_CHARACTERS,
    WEATHER_CURRENT_FIELDS,
    WEATHER_HOURLY_FIELDS,
    WEATHER_MAX_FORECAST_DAYS,
    WEATHER_MAX_LOCATION_CHARACTERS,
    WEATHER_MAX_RESPONSE_BYTES,
    WEATHER_REQUEST_TIMEOUT_SECONDS,
)
from source.utils.logger import logger


def _json_response(
    success : bool,
    status : str,
    **values : object,
) -> str:

    return json.dumps(
        obj = {
            "success" : success,
            "status" : status,
            **values,
        },
        ensure_ascii = False,
    )


def _get_json(
    client : httpx.Client,
    url : str,
    params : dict[
        str,
        object
    ],
) -> dict:

    with client.stream(
        "GET",
        url,
        params = params,
    ) as response:

        response.raise_for_status()

        content = bytearray()

        for chunk in response.iter_bytes():

            content.extend(
                chunk,
            )

            if len(
                content,
            ) > WEATHER_MAX_RESPONSE_BYTES:

                raise ValueError(
                    "response_too_large",
                )

    payload = json.loads(
        s = content,
    )

    if not isinstance(
        payload,
        dict,
    ):

        raise ValueError(
            "invalid_response",
        )

    return payload


def get_weather_and_air_quality(
    location : str,
    forecast_days : int = 3,
) -> str:
    """Resolve a place and return current conditions, forecast, and AQI."""

    place = " ".join(
        location.split(),
    )

    if not place:

        return _json_response(
            success = False,
            status = "empty_location",
        )

    if len(
        place,
    ) > WEATHER_MAX_LOCATION_CHARACTERS:

        return _json_response(
            success = False,
            status = "location_too_long",
        )

    days = max(
        1,
        min(
            int(
                forecast_days,
            ),
            WEATHER_MAX_FORECAST_DAYS,
        ),
    )

    try:

        with httpx.Client(
            timeout = httpx.Timeout(
                WEATHER_REQUEST_TIMEOUT_SECONDS,
            ),
            follow_redirects = False,
            headers = {
                "User-Agent" : "Galaxy-AI-Agent/1.0",
            },
        ) as client:

            coordinate_match = re.fullmatch(
                r"\s*(-?\d{1,3}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)\s*",
                place,
            )

            if coordinate_match:

                latitude, longitude, = map(
                    float,
                    coordinate_match.groups(),
                )

                if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:

                    return _json_response(
                        success = False,
                        status = "invalid_coordinates",
                    )

                resolved_location = {
                    "name" : "Current location",
                    "admin1" : None,
                    "country" : None,
                    "latitude" : latitude,
                    "longitude" : longitude,
                    "timezone" : None,
                }

            else:

                geocoding = _get_json(
                    client,
                    url = OPEN_METEO_GEOCODING_URL,
                    params = {
                        "name" : place,
                        "count" : 1,
                        "language" : "en",
                        "format" : "json",
                    },
                )

                matches = geocoding.get(
                    "results",
                )

                if not isinstance(
                    matches,
                    list,
                ) or not matches:

                    return _json_response(
                        success = True,
                        status = "location_not_found",
                        location = place,
                    )

                match = matches[0]

                latitude, longitude, = float(
                    match["latitude"],
                ), float(
                    match["longitude"],
                ),

                resolved_location = {
                    "name" : str(
                        object = match.get(
                            "name",
                            place,
                        ),
                    ),
                    "admin1" : match.get(
                        "admin1",
                    ),
                    "country" : match.get(
                        "country",
                    ),
                    "latitude" : latitude,
                    "longitude" : longitude,
                    "timezone" : match.get(
                        "timezone",
                    ),
                }

            weather_params = {
                "latitude" : latitude,
                "longitude" : longitude,
                "current" : WEATHER_CURRENT_FIELDS,
                "hourly" : WEATHER_HOURLY_FIELDS,
                "daily" : "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset",
                "forecast_days" : days,
                "timezone" : "auto",
            }

            air_params = {
                "latitude" : latitude,
                "longitude" : longitude,
                "current" : "european_aqi,us_aqi,pm2_5,pm10,nitrogen_dioxide,ozone",
                "timezone" : "auto",
            }

            with ThreadPoolExecutor(
                max_workers = 2,
            ) as executor:

                weather_future = executor.submit(
                    _get_json,
                    client,
                    OPEN_METEO_FORECAST_URL,
                    weather_params,
                )

                air_future = executor.submit(
                    _get_json,
                    client,
                    OPEN_METEO_AIR_QUALITY_URL,
                    air_params,
                )

                weather = weather_future.result()

                air = air_future.result()

        return _json_response(
            success = True,
            status = "ok",
            location = resolved_location,
            current_weather = weather.get(
                "current",
                {},
            ),
            hourly_forecast = weather.get(
                "hourly",
                {},
            ),
            daily_forecast = weather.get(
                "daily",
                {},
            ),
            air_quality = air.get(
                "current",
                {},
            ),
            attribution = "Weather and air-quality data provided by Open-Meteo.",
        )

    except httpx.TimeoutException:

        return _json_response(
            success = False,
            status = "provider_timeout",
        )

    except httpx.HTTPStatusError as error:

        logger.warning(
            "Open-Meteo lookup returned HTTP %s",
            error.response.status_code,
        )

        return _json_response(
            success = False,
            status = "provider_error",
            http_status = error.response.status_code,
        )

    except (
            httpx.HTTPError,
            ValueError,
            KeyError,
            TypeError,
    ) as error:

        logger.warning(
            "Open-Meteo lookup failed: %s",
            type(
                error,
            ).__name__,
        )

        return _json_response(
            success = False,
            status = "invalid_provider_response",
            error = type(
                error,
            ).__name__,
        )

    except Exception as error:

        logger.exception(
            "Unexpected Open-Meteo lookup failure",
        )

        return _json_response(
            success = False,
            status = "unexpected_error",
            error = type(
                error,
            ).__name__,
        )


def estimate_route(
    origin : str,
    destination : str,
    mode : str = "driving",
) -> str:
    """Return an OSM-based route estimate; this does not include live traffic."""

    origin, destination, = " ".join(
        origin.split(),
    ), " ".join(
        destination.split(),
    ),

    if not origin or not destination:

        return _json_response(
            success = False,
            status = "empty_location",
        )

    if max(
        len(
            origin,
        ),
        len(
            destination,
        ),
    ) > ROUTE_MAX_LOCATION_CHARACTERS:

        return _json_response(
            success = False,
            status = "location_too_long",
        )

    if mode not in {
        "driving",
        "cycling",
        "walking",
    }:

        return _json_response(
            success = False,
            status = "unsupported_mode",
        )

    try:

        with httpx.Client(
            timeout = httpx.Timeout(
                WEATHER_REQUEST_TIMEOUT_SECONDS,
            ),
            follow_redirects = False,
            headers = {
                "User-Agent" : "Galaxy-AI-Agent/1.0 (route estimate; OpenStreetMap attribution)",
            },
        ) as client:

            places = []

            for query in (
                    origin,
                    destination,
            ):

                result = _get_json(
                    client,
                    url = OPEN_METEO_GEOCODING_URL,
                    params = {
                        "name" : query,
                        "count" : 1,
                        "language" : "en",
                        "format" : "json",
                    },
                ).get(
                    "results",
                )

                if not isinstance(
                    result,
                    list,
                ) or not result:

                    return _json_response(
                        success = True,
                        status = "location_not_found",
                        location = query,
                    )

                place = result[0]

                places.append(
                    {
                        "name" : str(
                            object = place.get(
                                "name",
                                query,
                            ),
                        ),
                        "country" : place.get(
                            "country",
                        ),
                        "latitude" : float(
                            place["latitude"],
                        ),
                        "longitude" : float(
                            place["longitude"],
                        ),
                    },
                )

            route_url = (f"{OSRM_ROUTE_URL}/{mode}/"
                         f"{places[0]['longitude']},{places[0]['latitude']};"
                         f"{places[1]['longitude']},{places[1]['latitude']}")

            route_data = _get_json(
                client,
                url = route_url,
                params = {
                    "overview" : "false",
                    "steps" : "false",
                    "alternatives" : "false",
                },
            )

        routes = route_data.get(
            "routes",
        )

        if route_data.get(
            "code",
        ) != "Ok" or not isinstance(
            routes,
            list,
        ) or not routes:

            return _json_response(
                True,
                "route_not_found",
            )

        best = routes[0]

        return _json_response(
            True,
            "ok",
            origin = places[0],
            destination = places[1],
            mode = mode,
            distance_km = round(
                float(
                    best["distance"],
                ) / 1000,
                2,
            ),
            estimated_duration_minutes = round(
                float(
                    best["duration"],
                ) / 60,
            ),
            live_traffic_included = False,
            attribution = "Routing by OSRM using © OpenStreetMap contributors (ODbL).",
        )

    except httpx.TimeoutException:

        return _json_response(
            False,
            "provider_timeout",
        )

    except httpx.HTTPStatusError as error:

        logger.warning(
            "Route provider returned HTTP %s",
            error.response.status_code,
        )

        return _json_response(
            False,
            "provider_error",
            http_status = error.response.status_code,
        )

    except (
            httpx.HTTPError,
            ValueError,
            KeyError,
            TypeError,
    ) as error:

        logger.warning(
            "Route lookup failed: %s",
            type(
                error,
            ).__name__,
        )

        return _json_response(
            False,
            "invalid_provider_response",
            error = type(
                error,
            ).__name__,
        )

    except Exception as error:

        logger.exception(
            "Unexpected route lookup failure",
        )

        return _json_response(
            False,
            "unexpected_error",
            error = type(
                error,
            ).__name__,
        )


def get_live_traffic(
    location : str,
) -> str:
    """Read traffic flow for the nearest road segment via TomTom."""

    place = " ".join(
        location.split(),
    )

    if not place:

        return _json_response(
            False,
            "empty_location",
        )

    if len(
        place,
    ) > TRAFFIC_MAX_LOCATION_CHARACTERS:

        return _json_response(
            False,
            "location_too_long",
        )

    if not TOMTOM_TRAFFIC_API_KEY:

        return _json_response(
            False,
            "configuration_required",
            required_environment_variable = "TOMTOM_TRAFFIC_API_KEY",
            setup_url = "https://developer.tomtom.com/how-to-get-tomtom-api-key",
        )

    try:

        with httpx.Client(
            timeout = httpx.Timeout(
                WEATHER_REQUEST_TIMEOUT_SECONDS,
            ),
            follow_redirects = False,
            headers = {
                "User-Agent" : "Galaxy-AI-Agent/1.0",
            },
        ) as client:

            geocoding = _get_json(
                client,
                OPEN_METEO_GEOCODING_URL,
                {
                    "name" : place,
                    "count" : 1,
                    "language" : "en",
                    "format" : "json",
                },
            )

            matches = geocoding.get(
                "results",
            )

            if not isinstance(
                matches,
                list,
            ) or not matches:

                return _json_response(
                    True,
                    "location_not_found",
                    location = place,
                )

            match = matches[0]

            latitude, longitude, = float(
                match["latitude"],
            ), float(
                match["longitude"],
            ),

            traffic = _get_json(
                client,
                TOMTOM_TRAFFIC_FLOW_URL,
                {
                    "point" : f"{latitude},{longitude}",
                    "unit" : "KMPH",
                    "key" : TOMTOM_TRAFFIC_API_KEY,
                },
            )

        flow = traffic.get(
            "flowSegmentData",
        )

        if not isinstance(
            flow,
            dict,
        ):

            return _json_response(
                False,
                "invalid_provider_response",
            )

        current_speed = float(
            flow["currentSpeed"],
        )

        free_flow_speed = float(
            flow["freeFlowSpeed"],
        )

        congestion_percent = (max(
            0,
            min(
                100,
                round(
                    number = (1 - current_speed / free_flow_speed) * 100,
                ),
            ),
        ) if free_flow_speed > 0 else None)

        return _json_response(
            success = True,
            status = "ok",
            location = {
                "name" : str(
                    object = match.get(
                        "name",
                        place,
                    ),
                ),
                "admin1" : match.get(
                    "admin1",
                ),
                "country" : match.get(
                    "country",
                ),
                "latitude" : latitude,
                "longitude" : longitude,
            },
            road_segment = flow.get(
                " roadName",
            ) or flow.get(
                "roadName",
            ),
            current_speed_kmh = current_speed,
            free_flow_speed_kmh = free_flow_speed,
            congestion_percent = congestion_percent,
            confidence = flow.get(
                "confidence",
            ),
            is_road_closed = bool(
                flow.get(
                    " roadClosure",
                    flow.get(
                        "roadClosure",
                        False,
                    ),
                ),
            ),
            source = "TomTom Traffic Flow",
            note = "Samples one nearest road segment; it is not an area-wide incident report.",
        )

    except httpx.TimeoutException:

        return _json_response(
            success = False,
            status = "provider_timeout",
        )

    except httpx.HTTPStatusError as error:

        logger.warning(
            "TomTom traffic lookup returned HTTP %s",
            error.response.status_code,
        )

        if error.response.status_code in {
            401,
            403,
        }:

            return _json_response(
                success = False,
                status = "provider_authentication_failed",
            )

        return _json_response(
            success = False,
            status = "provider_error",
            http_status = error.response.status_code,
        )

    except (
            httpx.HTTPError,
            ValueError,
            KeyError,
            TypeError,
    ) as error:

        logger.warning(
            "TomTom traffic lookup failed: %s",
            type(
                error,
            ).__name__,
        )

        return _json_response(
            success = False,
            status = "invalid_provider_response",
            error = type(
                error,
            ).__name__,
        )

    except Exception as error:

        logger.exception(
            "Unexpected TomTom traffic lookup failure",
        )

        return _json_response(
            success = False,
            status = "unexpected_error",
            error = type(
                error,
            ).__name__,
        )
