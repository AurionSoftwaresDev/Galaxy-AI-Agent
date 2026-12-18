from pydantic import BaseModel, Field

from source.config.toolConfigurations.weatherTravelConfig import (
    ROUTE_MAX_LOCATION_CHARACTERS,
    TRAFFIC_MAX_LOCATION_CHARACTERS,
    WEATHER_MAX_FORECAST_DAYS,
    WEATHER_MAX_LOCATION_CHARACTERS,
)


class WeatherLookupModel(BaseModel):
    
    location : str = Field(
        min_length = 1,
        max_length = WEATHER_MAX_LOCATION_CHARACTERS,
        description = "City, town, or place name to look up.",
    )
    
    forecast_days : int = Field(
        default = 3,
        ge = 1,
        le = WEATHER_MAX_FORECAST_DAYS,
        description = "Number of daily forecast days to return, from 1 to 7.",
    )


class RouteEstimateModel(BaseModel):
    
    origin : str = Field(min_length = 1, max_length = ROUTE_MAX_LOCATION_CHARACTERS)
    
    destination : str = Field(min_length = 1, max_length = ROUTE_MAX_LOCATION_CHARACTERS)
    
    mode : str = Field(
        default = "driving",
        pattern = "^(driving|cycling|walking)$",
        description = "Route profile supported by the configured OSRM service.",
    )


class TrafficLookupModel(BaseModel):
    
    location : str = Field(
        min_length = 1,
        max_length = TRAFFIC_MAX_LOCATION_CHARACTERS,
        description = "City, area, or landmark to check. The nearest routable road segment is sampled.",
    )