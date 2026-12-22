from pydantic import BaseModel, Field


class DesktopClickModel(BaseModel):
    
    x : int = Field(
        ge = 0,
        description = "Horizontal screen coordinate in pixels.",
    )
    
    y : int = Field(
        ge = 0,
        description = "Vertical screen coordinate in pixels.",
    )
    
    button : str = Field(
        default = "left",
        pattern = "^(left|right|middle)$",
    )
    
    clicks : int = Field(
        default = 1,
        ge = 1,
        le = 2,
        description = "One click or a double-click.",
    )


class DesktopScrollModel(BaseModel):
    
    amount : int = Field(
        ge = -10,
        le = 10,
        description = "Scroll units: positive scrolls up, negative scrolls down; range -10 to 10.",
    )


class DesktopHotkeyModel(BaseModel):
    
    keys : list[str] = Field(
        min_length = 2,
        max_length = 4,
        description = "A shortcut combination, such as [\"ctrl\", \"c\"].",
    )
