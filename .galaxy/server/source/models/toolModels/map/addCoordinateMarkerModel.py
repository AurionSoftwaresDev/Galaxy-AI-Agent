from pydantic import BaseModel, Field


class AddCoordinateMarkerModel(BaseModel):

    latitude : float = Field(
        ge = -90,
        le = 90,
    )
    
    longitude : float = Field(
        ge = -180,
        le = 180,
    )
    
    label : str = Field(
        default = "",
        max_length = 100,
        description = "Optional short label shown in the marker popup",
    )
