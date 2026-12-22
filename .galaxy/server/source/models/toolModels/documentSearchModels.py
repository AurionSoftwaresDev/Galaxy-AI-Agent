from pydantic import BaseModel, Field


class SearchLocalDocumentsModel(BaseModel):
    
    directory : str = Field(
        min_length = 1,
        description = "The exact directory to search. Search is limited to this directory and its subfolders.",
    )
    
    query : str = Field(
        min_length = 2,
        max_length = 200,
        description = "Text to find, matched case-insensitively.",
    )
    
    file_types : list[str] = Field(
        default_factory = list,
        max_length = 8,
        description = "Optional extension filters such as .md or .csv. Supported: txt, md, markdown, csv, json, yaml, yml, log.",
    )
    
    max_results : int = Field(
        default = 10,
        ge = 1,
        le = 20,
    )
