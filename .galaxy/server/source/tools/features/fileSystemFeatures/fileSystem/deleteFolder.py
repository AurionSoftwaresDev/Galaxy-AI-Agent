import json
import shutil
from pathlib import Path

from source.security.permissionManager import PermissionManager
from source.terminal.ui.context import terminalUI
from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger


def _result(success : bool, status : str, **details) -> str:
    
    return json.dumps(
        {
            "success" : success,
            "status" : status,
            **details
        },
        ensure_ascii = False,
        indent = 2
    )


def deleteFolder(
    folderPath : str,
    folderName : str,
    recursive : bool = False,
    dry_run : bool = False,
) -> str:
    
    path : Path | None = None
    
    try:
        
        path = ensure_allowed_path(Path(folderPath) / folderName)
        
        if not path.exists():
            
            return _result(
                success = False, 
                status = "folder_not_found", 
                path = str(object = path)
            )
        
        if not path.is_dir():
            
            return _result(
                success = False, 
                status = "not_a_folder",
                path = str(object = path)
            )
        
        if dry_run:
            
            return _result(
                success = True,
                status = "preview",
                path = str(path),
                recursive = recursive,
                actionPerformed = False
            )

        permission = PermissionManager(
            data = {
                "tool_name" : "delete_folder",
                "title" : "Agent Wants To Delete A Folder:",
                "details" : f'"{path}"; recursive={recursive}',
            },
            beforePrompt = terminalUI.pause,
            afterPrompt = terminalUI.resume,
        ).askPermission()
        
        if permission is not True:
            
            return _result(
                success = False, 
                status = "approval_denied", 
                path = str(object = path),
                recursive = recursive
            )

        if recursive:
            
            shutil.rmtree(path)
            
        else:
            
            path.rmdir()
        
        if path.exists():
            
            return _result(
                success = False,
                status = "verification_failed",
                path = str(object = path),
                recursive = recursive,
                error = "Folder still exists after delete."
            )
        
        logger.info("Deleted folder at %s", path)
        
        return _result(
            success = True, 
            status = "deleted", 
            path = str(object = path), 
            recursive = recursive, 
            verified = True
        )

    except PermissionError as exception:
        
        logger.warning("Folder deletion blocked: %s", exception)
        
        return _result(
            success = False,
            status = "permission_denied",
            path = str(path) if path else None,
            recursive = recursive,
            error = str(exception)
        )
    except OSError as exception:
        
        logger.exception("Folder deletion failed")
        
        return _result(
            success = False,
            status = "filesystem_error",
            path = str(object = path) if path else None,
            recursive = recursive,
            error = str(object = exception)
        )
    except Exception as exception:
        
        logger.exception("Unexpected folder deletion error")
        
        return _result(
            success = False,
            status = "unexpected_error",
            path = str(object = path) if path else None,
            recursive = recursive,
            error = type(exception).__name__
        )
