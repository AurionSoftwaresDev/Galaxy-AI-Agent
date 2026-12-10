from pathlib import Path

from source.tools.features.fileSystemFeatures.archive.compression.compressor import (
    ArchiveCompressor,
)
from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger


def archiveCompressor(
        sources : list[Path], 
        format : str = ".zip", 
        passwordProtected : dict[str, bool] | None = None,
        outputName : str = "archive.zip",
        outputPath : Path | None = None
    ) -> str:

    if passwordProtected is None:
        passwordProtected = {"Password": None, "Protected": False}
    logger.info("AI Agent Called archive_compressor Tool...")

    if len(sources) > 100 or len(outputName) > 240:
        return "Archive input is too large: limit sources to 100 and output name to 240 characters."

    try:
        sources = [ensure_allowed_path(path) for path in sources]
        outputPath = ensure_allowed_path(outputPath or Path.cwd())
        ensure_allowed_path(outputPath / outputName)
    except PermissionError as error:
        return str(error)

    archiveCompressor = ArchiveCompressor()

    compressorJSONResponse = archiveCompressor.compresss(
        sources             =        sources,
        format              =        format,
        outputPath          =        outputPath,
        outputName          =        outputName,
        passwordProtected   =        passwordProtected,
    )

    logger.info(f"AI Agent Successfully Created \"{ format }\" Archive At \"{ outputPath }\"")

    return compressorJSONResponse
