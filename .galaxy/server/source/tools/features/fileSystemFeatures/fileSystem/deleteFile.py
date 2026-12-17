import json
from pathlib import Path

from source.security.permissionManager import PermissionManager
from source.terminal.ui.context import terminalUI
from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger


def _result(success : bool, status : str, **details) -> str:
    
    return json.dumps(
        obj = {
            "success" : success,
            "status" : status,
            **details
        },
        ensure_ascii = False,
        indent = 2
    )


def deleteFile(filePath : str, fileName : str, dry_run : bool = False) -> str:
    
    path : Path | None = None
    
    try:
        
        path = ensure_allowed_path(Path(filePath) / fileName)
        
        if not path.exists():
            
            return _result(
                success = False, status = "file_not_found", path = str(path))
        
        if not path.is_file():
            
            return _result(
                success = False, 
                status = "not_a_file", 
                path = str(object = path))
        
        if dry_run:
            
            return _result(
                success = True, 
                status = "preview", 
                path = str(object = path), 
                actionPerformed = False
            )

        permission = PermissionManager(
            data = {
                "tool_name" : "delete_file",
                "title" : "Agent Wants To Delete A File:",
                "details" : f'"{path}"',
            },
            beforePrompt = terminalUI.pause,
            afterPrompt = terminalUI.resume,
        ).askPermission()
        
        if permission is not True:
            
            return _result(False, "approval_denied", path = str(path))

        path.unlink()
        
        if path.exists():
            
            return _result(
                success = False,
                status = "verification_failed",
                path = str(path),
                error = "File still exists after delete."
            )
        
        logger.info("Deleted file at %s", path)
        
        return _result(
            success = True, 
            status = "deleted", 
            path = str(object = path), 
            verified = True
        )

    except PermissionError as exception:
        
        logger.warning("File deletion blocked: %s", exception)
        
        return _result(
            success = False,
            status = "permission_denied",
            path = str(path) if path else None,
            error = str(exception)
        )

    except OSError as exception:
        
        logger.exception("File deletion failed")
        
        return _result(
            success = False,
            status = "filesystem_error",
            path = str(path) if path else None,
            error = str(exception)
        )

    except Exception as exception:
        
        logger.exception("Unexpected file deletion error")
        
        return _result(
            success = False,
            status = "unexpected_error",
            path = str(object = path) if path else None,
            error = type(exception).__name__
        )
