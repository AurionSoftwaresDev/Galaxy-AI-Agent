from langchain_core.tools import StructuredTool

from source.models.toolModels.fileSystemModels.undoFileSystemMoveModel import (
    UndoFileSystemMoveModel,
)
from source.tools.features.fileSystemFeatures.fileSystem.undoFileSystemMove import (
    undo_file_system_move,
)

undoFileSystemMoveTool : StructuredTool = StructuredTool.from_function(
    func=undo_file_system_move,
    name="undo_file_system_move",
    description=(
        "Undo one recent file/folder move using its returned undo_token. The token is single-use "
        "and expires after seven days. Approval is required; use dry_run=true to preview restoration. "
        "This does not undo file edits or any actions other than a recorded move."
    ),
    args_schema=UndoFileSystemMoveModel,
)
