import json
import shutil
from pathlib import Path

from source.memory.toolActionHistory import record_reversible_file_move
from source.security.permissionManager import PermissionManager
from source.terminal.ui.context import terminalUI
from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger


def _result(success : bool, status : str, **details : object) -> str:
    
    return json.dumps({"success" : success, "status" : status, **details}, indent = 2)


def moveFileSystemItem(
    sourcePath : str,
    sourceName : str,
    destinationPath : str,
    newName : str | None = None,
    dry_run : bool = False,
) -> str:
    
    """Move one file or folder and return a JSON result for every handled outcome."""
    
    source : Path | None = None
    
    destination : Path | None = None
    
    try:
        
        source = ensure_allowed_path(Path(sourcePath) / sourceName)
        
        targetDirectory = ensure_allowed_path(destinationPath)
        
        targetName = newName if newName is not None else source.name
        
        if not targetName or targetName in {".", ".."} or Path(targetName).name != targetName:
            
            return _result(
                False,
                "invalid_destination_name",
                error = "newName must be a single file or folder name."
            )

        destination = ensure_allowed_path(targetDirectory / targetName)
        
        if not source.exists():
            
            return _result(
                success = False,
                status = "source_not_found",
                source = str(object = source),
                destination = str(object = destination)
            )
        
        if not targetDirectory.is_dir():
            
            return _result(
                False,
                "destination_not_a_directory",
                source = str(source),
                destination = str(destination)
            )
        
        if destination.exists():
            
            return _result(
                False,
                "destination_already_exists",
                source = str(source),
                destination = str(destination)
            )
        
        if source.is_dir():
            
            try:
                
                destination.relative_to(source)
                
                return _result(
                    False,
                    "cannot_move_folder_into_itself",
                    source = str(source),
                    destination = str(destination)
                )
            
            except ValueError:
                
                pass

        if dry_run:
            return _result(True, "preview", source = str(source), destination = str(destination), itemType = "folder" if source.is_dir() else "file", actionPerformed = False)

        permissionManager = PermissionManager(
            data = {
                "tool_name" : "move_file_system_item",
                "title" : "Agent Wants To Move A File Or Folder:",
                "details" : f'"{source}" → "{destination}"',
            },
            beforePrompt = terminalUI.pause,
            afterPrompt = terminalUI.resume,
        )
        
        permission = permissionManager.askPermission()
        
        if isinstance(permission, dict):
            
            allowed = permission.get("Success", False)
            
            if not allowed:
                
                return _result(False, "approval_denied", approval = permission)
        elif permission is not True:
            
            return _result(False, "approval_denied")

        # Recheck immediately before moving to avoid silently replacing a new item.
        if destination.exists():
            
            return _result(
                False,
                "destination_already_exists",
                source = str(source),
                destination = str(destination)
            )
        
        shutil.move(str(source), str(destination))

        if not destination.exists() or source.exists():
            return _result(False, "verification_failed", source = str(source), destination = str(destination), error = "Move completed without the expected source/destination state.")

        item_type = "folder" if destination.is_dir() else "file"
        undo_token = None
        try:
            undo_token = record_reversible_file_move(
                original_path=str(source),
                moved_path=str(destination),
                item_type=item_type,
            )
        except Exception:
            logger.exception("Could not store reversible move metadata")
        
        logger.info("Moved filesystem item from %s to %s", source, destination)
        
        return _result(
            True,
            "moved",
            source = str(source),
            destination = str(destination),
            itemType = item_type,
            verified = True,
            undo_available = undo_token is not None,
            undo_token = undo_token,
        )
    
    except PermissionError as exception:
        
        logger.warning("Filesystem move blocked: %s", exception)
        
        return _result(False, "permission_denied", error = str(exception))
    
    except FileNotFoundError as exception:
        
        return _result(False, "path_not_found", error = str(exception))
    
    except OSError as exception:
        
        logger.exception("Filesystem move failed")
        
        return _result(
            False,
            "filesystem_error",
            error = str(exception),
            source = str(source) if source else sourcePath,
            destination = str(destination) if destination else destinationPath
        )
    
    except Exception as exception:
        
        logger.exception("Unexpected filesystem move error")
        
        return _result(False, "unexpected_error", error = str(exception))