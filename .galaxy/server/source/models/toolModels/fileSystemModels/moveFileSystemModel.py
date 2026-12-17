from pydantic import BaseModel, Field


class MoveFileSystemModel(BaseModel):
    
    sourcePath : str = Field(description = "Parent directory containing the file or folder to move.")
    
    sourceName : str = Field(description = "Name of the existing file or folder to move.")
    
    destinationPath : str = Field(
        description = "Existing destination directory that will receive the item."
    )
    
    newName : str | None = Field(
        default = None,
        description = "Optional new name for the moved item. If omitted, its current name is kept.",
    )

    dry_run : bool = Field(default = False, description = "Preview the move without asking for approval or changing files.")
