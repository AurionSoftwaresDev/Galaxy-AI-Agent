"""Validated, structured bridge from agent map tools to the desktop window."""

from source.gui.map.map import DesktopGlobeWindow
from source.models.toolModels.map.addCoordinateMarkerModel import (
    AddCoordinateMarkerModel,
)
from source.models.toolModels.map.calculateCoordinateDistanceModel import (
    CalculateCoordinateDistanceModel,
)
from source.models.toolModels.map.flyToLocationModel import FlyToLocationModel


class MapFunctions:

    def __init__(
        self,
        map_instance : DesktopGlobeWindow,
    ):
        
        self.map_instance = map_instance

    def calculate_coordinate_distance(
        self,
        meta_data : CalculateCoordinateDistanceModel,
    ) -> str | dict:
        
        return self.map_instance.calculate_coordinate_distance(
            mode = "agent",
            meta_data = meta_data.model_dump(),
        ) or {
            "success" : False,
            "error" : "Could not calculate distance for those coordinates.",
        }

    def add_coordinate_markers(
        self,
        meta_data : AddCoordinateMarkerModel,
    ) -> dict:
        
        return self.map_instance.add_coordinate_marker(
            mode = "agent",
            meta_data = meta_data.model_dump(),
        ) or {
            "success" : False,
            "error" : "Could not add marker; check map readiness.",
        }

    def fly_to_coordinate_location(
        self,
        meta_data : FlyToLocationModel,
    ) -> dict:
        
        return self.map_instance.fly_to_location(
            mode = "agent",
            meta_data = meta_data.model_dump(),
        ) or {
            "success" : False,
            "error" : "The map rejected the camera operation.",
        }
