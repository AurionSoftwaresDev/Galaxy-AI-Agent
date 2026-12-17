from langchain_core.tools import StructuredTool

from source.models.toolModels.fileSystemModels.moveFileSystemModel import (
    MoveFileSystemModel,
)
from source.tools.features.fileSystemFeatures.fileSystem.moveFileSystemItem import (
    moveFileSystemItem,
)

moveFileSystemItemTool : StructuredTool = StructuredTool.from_function(
    args_schema = MoveFileSystemModel,
    func = moveFileSystemItem,
    name = "move_file_system_item",
    description = """
        Move an existing file or folder to another existing directory.
        Provide sourcePath and sourceName for the item, destinationPath for the
        receiving directory, optionally newName to rename it, and dry_run=true
        to preview the move without changing files.
        The destination must not already contain an item with that name. Moving
        a folder into itself is rejected. This action always asks for approval.
        Returns a JSON object with success, status, and details; expected
        filesystem and approval errors are returned as JSON instead of raising.
    """,
)
