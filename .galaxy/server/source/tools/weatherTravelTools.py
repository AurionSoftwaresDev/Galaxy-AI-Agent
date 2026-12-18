"""LangChain declarations for weather and travel information tools."""

from langchain_core.tools import StructuredTool

from source.models.toolModels.weatherTravelModels import (
    RouteEstimateModel,
    TrafficLookupModel,
    WeatherLookupModel,
)
from source.tools.features.weatherTravel import (
    estimate_route,
    get_live_traffic,
    get_weather_and_air_quality,
)

getWeatherAndAirQualityTool: StructuredTool = StructuredTool.from_function(
    func=get_weather_and_air_quality,
    name="get_weather_and_air_quality",
    description=(
        "Get current weather, a short daily forecast, and air-quality readings for a city or place. "
        "Use for current or upcoming weather, AQI, PM2.5, PM10, ozone, or temperature questions. "
        "This is a read-only public lookup and does not require an API key."
    ),
    args_schema=WeatherLookupModel,
)

estimateRouteTool: StructuredTool = StructuredTool.from_function(
    func=estimate_route,
    name="estimate_route",
    description=(
        "Estimate road, cycling, or walking route distance and duration between two places. "
        "Uses OpenStreetMap routing data; this estimate does not include live traffic."
    ),
    args_schema=RouteEstimateModel,
)

getLiveTrafficTool: StructuredTool = StructuredTool.from_function(
    func=get_live_traffic,
    name="get_live_traffic",
    description=(
        "Check current traffic speed versus free-flow speed on the nearest road segment to a place. "
        "Requires TOMTOM_TRAFFIC_API_KEY in the backend environment. This samples one segment and does not "
        "provide area-wide incidents or route commute duration."
    ),
    args_schema=TrafficLookupModel,
)
