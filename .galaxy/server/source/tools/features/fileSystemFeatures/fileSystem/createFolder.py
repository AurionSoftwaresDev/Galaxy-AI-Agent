import json
from pathlib import Path

from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger


def _result(success : bool, status : str, **details : object) -> str:
    
    return json.dumps(
        {
            "success" : success,
            "status" : status,
            **details
        },
        ensure_ascii = False,
        indent = 2,
    )


def createFolder(path : str, folderName : str, parents : bool = True) -> str:
    
    logger.info("AI Agent Called create_folder Tool.")

    folderPath : Path | None = None

    try:
        
        folderPath = ensure_allowed_path(Path(path) / folderName)

        if folderPath.exists():
            
            if folderPath.is_dir():
                
                return _result(
                    True,
                    "already_exists",
                    path = str(folderPath),
                    folder_name = folderName,
                )
            
            return _result(
                False,
                "target_exists_not_directory",
                path = str(folderPath),
                folder_name = folderName,
            )

        folderPath.mkdir(parents = parents, exist_ok = False)

        if not folderPath.is_dir():
            
            return _result(
                False,
                "verification_failed",
                path = str(folderPath),
                folder_name = folderName,
            )

        logger.info("Created folder at %s", folderPath)
        
        return _result(
            True,
            "created",
            path = str(folderPath),
            folder_name = folderName,
            verified = True,
        )
    
    except PermissionError as error:
        
        logger.warning("Folder creation permission denied: %s", folderPath)
        
        return _result(
            False,
            "permission_denied",
            path = str(folderPath) if folderPath else None,
            error = str(error),
        )
    
    except OSError as error:
        
        logger.exception("Folder creation failed")
        
        status = "already_exists" if isinstance(error, FileExistsError) else "filesystem_error"
        
        return _result(
            isinstance(error,
                       FileExistsError) and folderPath is not None and folderPath.is_dir(),
            status,
            path = str(folderPath) if folderPath else None,
            folder_name = folderName,
            error = str(error),
        )
    
    except Exception as error:
        
        logger.exception("Unexpected folder creation error")
        
        return _result(
            False,
            "unexpected_error",
            path = str(folderPath) if folderPath else None,
            error = type(error).__name__,
        )
