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
    except Exception as error:
        logger.warning("Archive extraction path validation failed: %s", type(error).__name__)
        return json.dumps({"success": False, "status": "path_error", "error": str(error)})

    try:
        archiveExtractor = ArchiveExtractor()
        extractorJSONResponse = archiveExtractor.extract(
            format=format,
            archiveSourceFullPath=archiveSourceFullPath,
            archiveExtractOutputPath=archiveExtractOutputPath,
            archiveOutputNameFolder=archiveOutputNameFolder,
            archivePassword=archivePassword,
        )
        result = json.loads(extractorJSONResponse)
        extracted_path = Path(archiveExtractOutputPath) / (
            archiveOutputNameFolder or Path(archiveSourceFullPath).stem
        )
        entries = result if isinstance(result, list) else [result]
        reported_success = any(
            isinstance(entry, dict)
            and str(entry.get("Status", entry.get("status", ""))).casefold()
            in {"archive extracted", "success", "sent"}
            for entry in entries
        )
        if reported_success and not extracted_path.is_dir():
            return json.dumps({
                "success": False,
                "status": "verification_failed",
                "error": "Extractor reported success, but the output directory was not created.",
                "output_path": str(extracted_path),
            })
        return extractorJSONResponse
    except Exception as error:
        logger.exception("Archive extraction failed")
        return json.dumps({
            "success": False,
            "status": "failed",
            "error": type(error).__name__,
            "message": str(error),
        })
