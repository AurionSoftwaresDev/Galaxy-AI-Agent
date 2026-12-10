import json
from pathlib import Path, PurePath, PureWindowsPath

from source.security.permissionManager import PermissionManager
from source.tools.features.fileSystemFeatures.archive.extraction.extractor import (
    ArchiveExtractor,
)
from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger


def archiveExtractor(
        format : str,
        archiveSourceFullPath : str,
        archiveExtractOutputPath : str,
        archiveOutputNameFolder : str | None = None,
        archivePassword : str | None = None,
    ) -> str:

    logger.info("AI Agent Called archive_extractor Tool...")

    permission = PermissionManager(data={
        "tool_name": "archive_extractor",
        "title": "Galaxy AI wants to extract an archive",
        "details": f"Archive: {archiveSourceFullPath}\nDestination: {archiveExtractOutputPath}",
    }).askPermission()
    if permission is not True:
        return json.dumps(permission, indent=2)

    try:
        archiveSourceFullPath = str(ensure_allowed_path(archiveSourceFullPath))
        if Path(archiveSourceFullPath).stat().st_size > 1_073_741_824:
            return json.dumps({"Status": "Archive Too Large", "Maximum Compressed Bytes": 1_073_741_824})
        baseOutputPath = ensure_allowed_path(archiveExtractOutputPath)
        if archiveOutputNameFolder and (
            PurePath(archiveOutputNameFolder).name != archiveOutputNameFolder
            or PureWindowsPath(archiveOutputNameFolder).name != archiveOutputNameFolder
            or archiveOutputNameFolder in {".", ".."}
        ):
            return json.dumps({"Status": "Invalid Output Folder Name"})
        ensure_allowed_path(baseOutputPath / (archiveOutputNameFolder or Path(archiveSourceFullPath).stem))
        archiveExtractOutputPath = str(baseOutputPath)
    except OSError as error:
        return json.dumps({"Status": "Path Not Allowed", "Error": str(error)})

    archiveExtractor = ArchiveExtractor()

    extractorJSONResponse = archiveExtractor.extract(
        format                            =     format,
        archiveSourceFullPath             =     archiveSourceFullPath,
        archiveExtractOutputPath          =     archiveExtractOutputPath,
        archiveOutputNameFolder           =     archiveOutputNameFolder,
        archivePassword                   =     archivePassword,
    )

    logger.info(f"AI Agent Successfully Extracted \"{ archiveSourceFullPath }\" At : \"{ archiveExtractOutputPath }\"")

    return extractorJSONResponse
