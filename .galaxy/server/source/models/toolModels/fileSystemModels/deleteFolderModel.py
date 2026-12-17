from pydantic import BaseModel, Field


class DeleteFolderModel(BaseModel):

    folderPath : str = Field(
        description=(
            "The parent directory containing the folder that needs to be deleted."
        )
    )

    folderName : str = Field(
        description=(
            "The name of the folder that needs to be deleted."
        )
    )

    recursive : bool = Field(default = False, description = "Delete folder contents recursively when true.")

    dry_run : bool = Field(default = False, description = "Preview the deletion without asking for approval or changing files.")
