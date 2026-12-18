import json
from pathlib import Path

from source.tools.features.fileSystemFeatures.archive.compression.compressor import (
    ArchiveCompressor,
)
from source.utils.logger import logger


def archiveCompressor(
    sources : list[Path],
    format : str = ".zip",
    passwordProtected : dict[str,
                            str | bool | None
                        ] | None = None,
    outputName : str = "archive.zip",
    outputPath : Path | None = None,
) -> str:
    
    logger.info("AI Agent Called archive_compressor Tool...")

    try:
        
        return ArchiveCompressor().compresss(
            sources = sources,
            format = format,
            outputPath = outputPath,
            outputName = outputName,
            passwordProtected = passwordProtected,
        )
    
    except Exception as error:
        
        logger.exception("Unexpected archive compressor tool error")
        
        return json.dumps(
            {
                "success" : False,
                "status" : "unexpected_error",
                "error" : type(error).__name__,
            },
            ensure_ascii = False,
            indent = 2,
        )
