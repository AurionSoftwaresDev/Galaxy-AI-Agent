from typing import Literal

from pydantic import BaseModel, Field


class MapModeModel(BaseModel):
    
    mode : Literal[
        "globe",
        "street",
        "satellite",
        "hybrid",
        "terrain",
        "buildings"
    ]


class MapThemeModel(BaseModel):
    
    theme : Literal[
        "stark",
        "dark",
        "light",
        "voyager"
    ]


class MapCameraModel(BaseModel):
    
    mode : Literal[
        "2d",
        "3d"
    ]


class MapMarkerIdModel(BaseModel):
    
    marker_id : int = Field(
        ge = 1,
        le = 500,
    )
