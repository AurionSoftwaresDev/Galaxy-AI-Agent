from pydantic import BaseModel, Field


class UndoFileSystemMoveModel(BaseModel):

    undo_token : str = Field(
        min_length=32,
        max_length=32,
        description="Single-use token returned by a successful move_file_system_item operation.",
    )

    dry_run : bool = Field(
        default=False,
        description="Preview restoration paths without approval or filesystem changes.",
    )
