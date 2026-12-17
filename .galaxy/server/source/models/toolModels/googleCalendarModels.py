from pydantic import BaseModel, Field


class SearchCalendarEventsModel(BaseModel):
    
    time_min : str | None = Field(
        default = None,
        description = "RFC3339 date-time with timezone. Defaults to now."
    )
    
    time_max : str | None = Field(
        default = None,
        description = "RFC3339 date-time with timezone. Defaults to seven days from now."
    )
    
    query : str | None = Field(
        default = None,
        max_length = 200,
        description = "Optional text to search event details."
    )
    
    calendar_id : str = Field(default = "primary", min_length = 1, max_length = 200)
    
    limit : int = Field(
        default = 25, 
        ge = 1, 
        le = 100
    )
