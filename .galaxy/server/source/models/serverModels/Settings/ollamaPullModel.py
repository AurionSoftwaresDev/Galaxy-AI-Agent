from pydantic import BaseModel, Field


class OllamaPullRequest(BaseModel):
    
    model : str = Field(
        min_length = 1, 
        max_length = 100, 
        pattern = r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$"
    )
