from pydantic import BaseModel, Field


class ListToolActionHistoryModel(BaseModel):
    
    limit : int = Field(
        default = 20, 
        ge = 1, 
        le = 100
    )
    
    tool_name : str | None = Field(default = None, max_length = 100)
