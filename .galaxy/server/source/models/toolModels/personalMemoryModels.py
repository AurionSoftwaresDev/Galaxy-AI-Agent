from pydantic import BaseModel, Field


class RememberPersonalFactModel(BaseModel):
    
    content : str = Field(
        description = "A concise fact or preference the user explicitly asked Galaxy to remember."
    )
    
    category : str = Field(
        default = "general",
        description = "Short category such as preference, project, or person.",
    )
    
    tags : list[str] = Field(
        default_factory = list, 
        description = "Optional short search tags."
    )


class SearchPersonalMemoryModel(BaseModel):
    
    query : str = Field(
        description = "Keywords or a question to find relevant saved memories."
    )
    limit : int = Field(
        default = 8, 
        ge = 1, 
        le = 20
    )


class ListPersonalMemoriesModel(BaseModel):
    
    limit : int = Field(
        default = 10, 
        ge = 1, 
        le = 30
    )


class ForgetPersonalMemoryModel(BaseModel):
    
    memory_id : int = Field(
        gt = 0, 
        description = "ID returned by search or list memory."
    )
