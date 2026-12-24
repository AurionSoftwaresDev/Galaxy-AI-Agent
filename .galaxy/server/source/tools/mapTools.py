import json

from langchain_core.tools import StructuredTool

from source.gui.guiDispatcher import call_on_gui
from source.models.toolModels.map.addCoordinateMarkerModel import (
    AddCoordinateMarkerModel,
)
from source.models.toolModels.map.calculateCoordinateDistanceModel import (
    CalculateCoordinateDistanceModel,
)
from source.models.toolModels.map.flyToLocationModel import FlyToLocationModel
from source.models.toolModels.map.mapControlModels import (
    MapCameraModel,
    MapMarkerIdModel,
    MapModeModel,
    MapThemeModel,
)


def _openMapFromAgent() -> str:
    
    from source.tools.features.openMap import openMap

    try:
        
        return json.dumps(
            call_on_gui(
                openMap,
            ),
            ensure_ascii = False,
        )
    
    except Exception as error:
        
        return json.dumps(
            {
                "success" : False,
                "error" : str(
                    error,
                ),
            },
        )


def _getMapFunctions():
    
    from source.gui.map.mapContextShared import mapFunctions

    return mapFunctions


def _runMapFunction(
    function_name : str,
    meta_data,
) -> dict:
    
    functions = _getMapFunctions()
    
    functions.map_instance.show()
    
    functions.map_instance.raise_()
    
    functions.map_instance.activateWindow()
    
    return getattr(
        functions,
        function_name,
    )(
        meta_data,
    )


def _flyToLocation(
    latitude : float,
    longitude : float,
    zoom : float = 10,
    pitch : float = 0,
    bearing : float = 0,
) -> str:

    meta_data = FlyToLocationModel(
        latitude = latitude,
        longitude = longitude,
        zoom = zoom,
        pitch = pitch,
        bearing = bearing,
    )
    
    try:
        
        return call_on_gui(
            lambda: _runMapFunction(
                "fly_to_coordinate_location",
                meta_data,
            ),
        )
    
    except Exception as error:
        
        return json.dumps(
            {
                "success" : False,
                "error" : str(
                    error,
                ),
            },
        )


def _addCoordinateMarker(
    latitude : float,
    longitude : float,
    label : str = "",
) -> str:

    meta_data = AddCoordinateMarkerModel(
        latitude = latitude,
        longitude = longitude,
        label = label,
    )
    
    try:
        
        return call_on_gui(
            lambda: _runMapFunction(
                "add_coordinate_markers",
                meta_data,
            ),
        )
    
    except Exception as error:
        
        return json.dumps(
            {
                "success" : False,
                "error" : str(
                    error,
                ),
            },
        )


def _calculateCoordinateDistance(
    latitude_a : float,
    latitude_b : float,
    longitude_a : float,
    longitude_b : float,
) -> str:

    meta_data = CalculateCoordinateDistanceModel(
        latitude_a = latitude_a,
        latitude_b = latitude_b,
        longitude_a = longitude_a,
        longitude_b = longitude_b,
    )
    
    try:
        
        return call_on_gui(
            lambda: _runMapFunction(
                "calculate_coordinate_distance",
                meta_data,
            ),
        )
    
    except Exception as error:
        
        return json.dumps(
            {
                "success" : False,
                "error" : str(
                    error,
                ),
            },
        )


def _mapAction(
    function : str,
    value : str | None = None,
) -> str:
    
    try:
        
        from source.gui.map.mapContextShared import map_window_instance
        
        call_on_gui(
            lambda: (map_window_instance.show(), map_window_instance.raise_(),
                             map_window_instance.activateWindow()),
        )
        
        callback = lambda: getattr(
            map_window_instance,
            function,
        )(
            value,
        ) if value is not None else getattr(
            map_window_instance,
            function,
        )()
        
        result = call_on_gui(
            callback,
        )
        
        if isinstance(
            result,
            dict,
        ) and result.get(
            "success",
        ) is False:
            
            return json.dumps(
                result,
                ensure_ascii = False,
            )
        
        state = call_on_gui(
            map_window_instance.map_status,
        )
        
        return json.dumps(
            {
                "success" : True,
                "result" : result,
                "map" : state,
            },
            ensure_ascii = False,
        )
    
    except Exception as error:
        
        return json.dumps(
            {
                "success" : False,
                "error" : str(
                    error,
                ),
            },
        )


def _changeMapMode(mode: str) -> str:
    return _mapAction("change_mode", mode)


def _changeMapTheme(theme: str) -> str:
    return _mapAction("change_theme", theme)


def _changeMapCamera(mode: str) -> str:
    return _mapAction("set_camera", mode)


def _getMapState() -> str:
    
    try:
        
        from source.gui.map.mapContextShared import map_window_instance
        
        return json.dumps(
            call_on_gui(
                map_window_instance.map_status,
            ),
            ensure_ascii = False,
        )
    
    except Exception as error:
        
        return json.dumps(
            {
                "success" : False,
                "error" : str(
                    error,
                ),
            },
        )


def _listMapMarkers() -> str:
    
    try:
        
        from source.gui.map.mapContextShared import map_window_instance
        
        call_on_gui(
            lambda: (map_window_instance.show(), map_window_instance.raise_(),
                             map_window_instance.activateWindow()),
        )
        
        return json.dumps(
            call_on_gui(
                lambda: map_window_instance.run_map_javascript(
                    "listMarkers",
                ),
            ),
            ensure_ascii = False,
        )
    
    except Exception as error:
        
        return json.dumps(
            {
                "success" : False,
                "error" : str(
                    error,
                ),
            },
        )


def _removeMapMarker(
    marker_id : int,
) -> str:
    
    try:
        
        from source.gui.map.mapContextShared import map_window_instance
        
        call_on_gui(
            lambda: (map_window_instance.show(), map_window_instance.raise_(),
                             map_window_instance.activateWindow()),
        )
        
        return json.dumps(
            call_on_gui(
                lambda: map_window_instance.run_map_javascript(
                    "removeMarker",
                    marker_id,
                ),
            ),
            ensure_ascii = False,
        )
    
    except Exception as error:
        
        return json.dumps(
            {
                "success" : False,
                "error" : str(
                    error,
                ),
            },
        )


openMapTool : StructuredTool = StructuredTool.from_function(
    name = "open_map",
    func = _openMapFromAgent,
    description = """
        Opens the interactive geographical map interface powered by MapLibre GL JS.
        
        Use this tool when the user explicitly requests to open, display, or
        explore the interactive map.
        
        The map provides the following visualization modes:
        - Globe: 3D globe visualization.
        - Street: Standard street map.
        - Satellite: Satellite imagery.
        - Hybrid: Satellite imagery with geographical details.
        - Terrain: 3D terrain visualization.
        - Buildings: 3D building visualization.
        
        Available map appearance themes:
        - Stark Blue
        - Dark Matter
        - Positron Light
        - Voyager
        
        Users can switch between supported map modes and appearance themes
        directly through the map interface.
        
        The map also supports geographical navigation, multiple location
        markers, and coordinate-based distance calculations.
        
        Do not call this tool if the map is already open and the user only
        wants to perform an operation on the existing map.
    """,
)

flyToLocationTool : StructuredTool = StructuredTool.from_function(
    name = "fly_to_location_on_map",
    func = _flyToLocation,
    args_schema = FlyToLocationModel,
    description = """
        Navigates the interactive map camera to a specified geographical
        location using latitude and longitude coordinates.
        
        Use this tool when the user wants to:
        - Navigate to a specific geographical location.
        - Focus the map on a particular coordinate.
        - Zoom into or explore a specific geographical area.
        - Change the current map camera position.
        
        Parameters:
        - latitude: Latitude of the target location in decimal degrees.
          Valid range: -90 to 90.
        - longitude: Longitude of the target location in decimal degrees.
          Valid range: -180 to 180.
        - zoom: Desired map zoom level. Must follow the map application's
          supported zoom configuration.
        
        This operation updates the map camera position and zoom level.
        It does not add a location marker.
        
        Do not call this tool when the user only wants to add a marker
        or calculate the distance between two locations.
    """,
)

addMarkerOnCoordinateTool : StructuredTool = StructuredTool.from_function(
    name = "add_marker_on_coordinate_on_map",
    func = _addCoordinateMarker,
    args_schema = AddCoordinateMarkerModel,
    description = """
        Adds a geographical location marker to the interactive map using
        the specified latitude and longitude coordinates.
        
        Use this tool when the user wants to:
        - Pin or mark a geographical location.
        - Highlight a specific coordinate on the map.
        - Add a visual reference point.
        - Mark multiple geographical locations on the map.
        
        Parameters:
        - latitude: Latitude of the location in decimal degrees.
          Valid range: -90 to 90.
        - longitude: Longitude of the location in decimal degrees.
          Valid range: -180 to 180.
        
        The map supports multiple location markers, allowing users to
        visualize several geographical points simultaneously.
        
        Adding a marker is independent of map camera navigation.
        
        Do not call this tool when the user only wants to navigate
        the map without adding a marker.
    """,
)

calculateCoordinateDistanceTool : StructuredTool = StructuredTool.from_function(
    name = "calculate_coordinate_distance_on_map",
    func = _calculateCoordinateDistance,
    args_schema = CalculateCoordinateDistanceModel,
    description = """
        Calculates the geographical distance between two locations using
        their latitude and longitude coordinates.
        
        Use this tool when the user wants to:
        - Calculate the distance between two geographical locations.
        - Find the geographical separation between two coordinate points.
        - Compare the distance between two locations.
        
        Parameters:
        - latitude_a: Latitude of the first location in decimal degrees.
          Valid range: -90 to 90.
        - longitude_a: Longitude of the first location in decimal degrees.
          Valid range: -180 to 180.
        - latitude_b: Latitude of the second location in decimal degrees.
          Valid range: -90 to 90.
        - longitude_b: Longitude of the second location in decimal degrees.
          Valid range: -180 to 180.
        
        The calculation returns the geographical distance in kilometers.
        
        The calculation is coordinate-based and does not represent
        road distance, driving distance, or travel time.
        
        Use this tool when both geographical coordinate pairs are available.
        Do not assume coordinates if they have not been provided or resolved.
    """,
)

changeMapModeTool : StructuredTool = StructuredTool.from_function(
    name = "change_map_mode",
    func = _changeMapMode,
    args_schema = MapModeModel,
    description = "Change the open Galaxy map layer. Supported values: globe, street, satellite, hybrid, terrain, buildings. Returns the resulting map state or an actionable error.",
)

changeMapThemeTool : StructuredTool = StructuredTool.from_function(
    name = "change_map_theme",
    func = _changeMapTheme,
    args_schema = MapThemeModel,
    description = "Change the open map appearance to stark, dark, light, or voyager and return the map state.",
)

changeMapCameraTool : StructuredTool = StructuredTool.from_function(
    name = "change_map_camera",
    func = _changeMapCamera,
    args_schema = MapCameraModel,
    description = "Set the open map camera to 2D or 3D and return the updated state.",
)

getMapStateTool : StructuredTool = StructuredTool.from_function(
    name = "get_map_state",
    func = _getMapState,
    description = "Return the current map mode, style, camera, center, zoom, pitch, bearing, readiness, and marker count.",
)

listMapMarkersTool : StructuredTool = StructuredTool.from_function(
    name = "list_map_markers",
    func = _listMapMarkers,
    description = "List current map marker IDs, labels, and coordinates. Use these IDs to remove an individual marker.",
)

removeMapMarkerTool : StructuredTool = StructuredTool.from_function(
    name = "remove_map_marker",
    func = _removeMapMarker,
    args_schema = MapMarkerIdModel,
    description = "Remove one marker by marker_id returned from add_marker_on_coordinate_on_map or list_map_markers.",
)

clearMapMarkersTool : StructuredTool = StructuredTool.from_function(
    name = "clear_map_markers",
    func = lambda: _mapAction(
        "clear_markers",
    ),
    description = "Clear every map marker and current measurement/line overlay. Only call when the user asks to clear the map overlays.",
)
