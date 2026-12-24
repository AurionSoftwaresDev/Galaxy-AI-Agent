from pathlib import Path

from source.config.RootPaths import BACKEND_PATH

APP_TITLE : str = "Galaxy Map"
MAPLIBRE_VERSION : str = "5.12.0"
CURRENT_DIR : Path = BACKEND_PATH
STATIC_DIR : Path = CURRENT_DIR / "static"
JS_PATH : Path = STATIC_DIR / "maplibre-gl.js"
CSS_PATH : Path = STATIC_DIR / "maplibre-gl.css"
MODES : list[tuple[str, str]] = [
    ("globe", "◉   3D Globe"),
    ("street", "⌖   Street Map"),
    ("satellite", "◈   Satellite"),
    ("hybrid", "▧   Hybrid"),
    ("terrain", "▲   3D Terrain"),
    ("buildings", "▦   3D Buildings"),
]

MAP_APPEARANCE : list[tuple[str, str]] = [
    ("stark", "✦   Stark Blue"),
    ("dark", "◐   Dark Matter"),
    ("light", "☼   Positron Light"),
    ("voyager", "◇   Voyager"),
]

MAP_DEFAULT_LOCATIONS : list[tuple] = [
    ("Point A longitude", "78.9629"),
    ("Point A latitude", "20.5937"),
    ("Point B longitude", "77.5946"),
    ("Point B latitude", "12.9716"),
]
