from pydantic import BaseModel, Field


class FlyToLocationModel(BaseModel):

    latitude : float = Field(
        ge = -90,
        le = 90,
    )
    
    longitude : float = Field(
        ge = -180,
        le = 180,
    )
    
    zoom : float = Field(
        default = 10,
        ge = 0,
        le = 20,
    )
    
    pitch : float = Field(
        default = 0,
        ge = 0,
        le = 85,
        description = "Optional camera pitch in degrees",
    )
    
    bearing : float = Field(
        default = 0,
        ge = -180,
        le = 180,
        description = "Optional map rotation in degrees",
    )
