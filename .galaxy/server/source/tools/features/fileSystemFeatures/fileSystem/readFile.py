import json
from pathlib import Path

from source.config.toolConfigurations.fileSystemConfig import FILESYSTEM_READ_MAX_BYTES
from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger


def _result(status : str, **details : object) -> str:
    
    return json.dumps(
        {
            "success" : status == "read",
            "status" : status,
            **details
        },
        ensure_ascii = False,
        indent = 2,
    )


def readFile(filePath : str, fileName : str) -> str:
    
    logger.info("AI Agent Called read_file Tool...")

    try:
        
        fullPath = ensure_allowed_path(Path(filePath) / fileName)
    
    except (PermissionError, OSError, ValueError, TypeError) as error:
        
        return _result("path_not_allowed", error = str(error))

    try:
        
        if not fullPath.is_file():
            
            return _result("not_a_file", path = str(fullPath))

        if fullPath.stat().st_size > FILESYSTEM_READ_MAX_BYTES:
            
            return _result(
                "file_too_large",
                path = str(fullPath),
                maximum_bytes = FILESYSTEM_READ_MAX_BYTES,
            )

        logger.info('AI Agent Reading "%s" File At: "%s"', fileName, fullPath)

        # Read one byte beyond the limit so a file that grows after stat is
        # still rejected without allocating an unbounded buffer.
        with fullPath.open("rb") as file:
            
            content = file.read(FILESYSTEM_READ_MAX_BYTES + 1)

        if len(content) > FILESYSTEM_READ_MAX_BYTES:
            
            return _result(
                "file_too_large",
                path = str(fullPath),
                maximum_bytes = FILESYSTEM_READ_MAX_BYTES,
            )

        fileContent = content.decode("utf-8")
        
        logger.info('AI Agent Successfully Read File At: "%s"', fullPath)
        
        # Preserve the established plain-text success contract for the agent.
        return fileContent
    
    except FileNotFoundError:
        
        return _result("file_not_found", path = str(fullPath))
    
    except UnicodeDecodeError:
        
        logger.warning("File is not UTF-8 text: %s", fullPath)
        
        return _result("unsupported_encoding", path = str(fullPath))
    
    except PermissionError as error:
        
        logger.warning("File read permission denied: %s", fullPath)
        
        return _result("permission_denied", path = str(fullPath), error = str(error))
    
    except OSError as error:
        
        logger.exception("File read failed: %s", fullPath)
        
        return _result("filesystem_error", path = str(fullPath), error = str(error))
    
    except Exception as error:
        
        logger.exception("Unexpected file read error")
        
        return _result("unexpected_error", error = type(error).__name__)
