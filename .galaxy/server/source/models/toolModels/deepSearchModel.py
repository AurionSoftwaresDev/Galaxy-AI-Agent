from pydantic import BaseModel, Field


class DeepSearchSchema(BaseModel):

    query : str = Field(
        description = "Research question or topic to investigate across multiple web sources"
    )
    
    max_results : int = Field(
        default = 5, 
        ge = 1, 
        le = 10, 
        description = "Number of search results to review"
    )

    pages_to_fetch : int = Field(
        default = 3, 
        ge = 1, 
        le = 5, 
        description = "Maximum number of result pages to read"
    )
