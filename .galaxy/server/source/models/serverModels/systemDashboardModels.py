"""Request models for local desktop dashboard routes."""

from pydantic import BaseModel, Field


class EnvironmentValueUpdate(BaseModel):
    
    name : str = Field(
        min_length = 1, 
        max_length = 80, 
        pattern = r"^[A-Z][A-Z0-9_]*$"
    )
    
    value : str = Field(
        max_length = 4096
    )


class MCPDiscoveryRequest(BaseModel):
    
    server_name : str = Field(
        min_length = 1, 
        max_length = 80, 
        pattern = r"^[A-Za-z0-9_-]+$"
    )
