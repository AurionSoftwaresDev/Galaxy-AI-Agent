import json
from pathlib import Path
from typing import Literal

from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger

_MAX_CONTENT_CHARS = 1_048_576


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


def createFile(
    path : str,
    fileName : str,
    content : str,
    mode : Literal["w",
                  "a",
                  "x",
                  "r+",
                  "x+",
                  "w+"],
    dry_run : bool = False,
) -> str:

    target : Path | None = None
    
    try:
        
        if not isinstance(content, str) or len(content) > _MAX_CONTENT_CHARS:
            
            return _result(False, "content_too_large", maximum_characters = _MAX_CONTENT_CHARS)

        target = ensure_allowed_path(Path(path) / fileName)
        
        if target.exists() and target.is_dir():
            
            return _result(False, "target_is_directory", path = str(target))

        if dry_run:
            
            return _result(
                True,
                "preview",
                path = str(target),
                write_mode = mode,
                already_exists = target.exists(),
                action_performed = False,
            )

        if target.exists():
            
            return _result(False, "already_exists", path = str(target), write_mode = mode)

        target.parent.mkdir(parents = True, exist_ok = True)
        
        with target.open(mode = mode, encoding = "utf-8") as output_file:
            
            written = output_file.write(content)

        verified = target.is_file() and written == len(content)
        
        if not verified:
            
            return _result(False, "verification_failed", path = str(target))

        logger.info("Created file at %s", target)
        
        return _result(
            True,
            "created",
            path = str(target),
            write_mode = mode,
            characters_written = written,
            verified = True,
        )
    
    except PermissionError as exception:
        
        return _result(
            False,
            "permission_denied",
            path = str(target) if target else None,
            error = str(exception)
        )
    
    except OSError as exception:
        
        logger.exception("File creation failed")
        
        return _result(
            False,
            "filesystem_error",
            path = str(target) if target else None,
            error = str(exception)
        )
    
    except Exception as exception:
        
        logger.exception("Unexpected file creation error")
        
        return _result(
            False,
            "unexpected_error",
            path = str(target) if target else None,
            error = type(exception).__name__
        )
