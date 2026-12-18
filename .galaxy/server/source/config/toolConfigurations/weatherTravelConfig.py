"""Limits and endpoints for public weather and air-quality lookups."""

import os

OPEN_METEO_GEOCODING_URL : str = "https://geocoding-api.open-meteo.com/v1/search"
OPEN_METEO_FORECAST_URL : str = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_AIR_QUALITY_URL : str = "https://air-quality-api.open-meteo.com/v1/air-quality"
OSRM_ROUTE_URL : str = "https://router.project-osrm.org/route/v1"

WEATHER_REQUEST_TIMEOUT_SECONDS : float = 12.0
WEATHER_MAX_RESPONSE_BYTES : int = 512_000
WEATHER_MAX_FORECAST_DAYS : int = 7
WEATHER_MAX_LOCATION_CHARACTERS : int = 120

WEATHER_CURRENT_FIELDS : str = (
    "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,"
    "precipitation,weather_code,wind_speed_10m,wind_direction_10m,"
    "pressure_msl,visibility,uv_index"
)
WEATHER_HOURLY_FIELDS : str = (
    "temperature_2m,apparent_temperature,relative_humidity_2m,"
    "precipitation_probability,weather_code,wind_speed_10m,"
    "wind_direction_10m,uv_index"
)

ROUTE_MAX_LOCATION_CHARACTERS : int = 120

TOMTOM_TRAFFIC_FLOW_URL : str = (
    "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"
)
TOMTOM_TRAFFIC_API_KEY : str = os.getenv(
    key = "TOMTOM_TRAFFIC_API_KEY", 
    default = ""
).strip()

TRAFFIC_MAX_LOCATION_CHARACTERS : int = 120
