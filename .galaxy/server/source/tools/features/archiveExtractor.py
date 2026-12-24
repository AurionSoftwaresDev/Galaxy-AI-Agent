import json
import shutil
from pathlib import Path, PurePath, PureWindowsPath

from source.config.toolConfigurations.archiveExtractionConfig import (
    MAX_ARCHIVE_COMPRESSED_BYTES,
)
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

    logger.info(
        "AI Agent Called archive_extractor Tool...",
    )

    permission = PermissionManager(
        data = {
            "tool_name" : "archive_extractor",
            "title" : "Galaxy AI wants to extract an archive",
            "details" : (f"Format: {format}\n"
                        f"Archive: {archiveSourceFullPath}\n"
                        f"Destination: {archiveExtractOutputPath}\n"
                        f"Output folder: {archiveOutputNameFolder or '(default)'}\n"
                        f"Password supplied: {'yes' if archivePassword else 'no'}"),
        },
    ).askPermission()

    if permission is not True:

        return json.dumps(
            permission,
            indent = 2,
        )

    try:

        normalized_format = format.strip().casefold()

        if not normalized_format.startswith(
            ".",
        ):

            normalized_format = f".{normalized_format}"

        if normalized_format not in {
            ".zip",
            ".tar",
            ".7z",
            ".rar",
        }:

            return json.dumps(
                {
                    "success" : False,
                    "status" : "unsupported_format",
                    "supported_formats" : [
                        ".zip",
                        ".tar",
                        ".7z",
                        ".rar",
                    ],
                },
            )

        archiveSource = ensure_allowed_path(
            archiveSourceFullPath,
        )

        if not archiveSource.is_file():

            return json.dumps(
                {
                    "success" : False,
                    "status" : "archive_not_found",
                },
            )

        archiveSourceFullPath = str(
            archiveSource,
        )

        if archiveSource.stat().st_size > MAX_ARCHIVE_COMPRESSED_BYTES:

            return json.dumps(
                {
                    "success" : False,
                    "status" : "archive_too_large",
                    "maximum_compressed_bytes" : MAX_ARCHIVE_COMPRESSED_BYTES,
                },
            )

        baseOutputPath = ensure_allowed_path(
            archiveExtractOutputPath,
        )

        if archiveOutputNameFolder and (
            PurePath(
                archiveOutputNameFolder,
            ).name != archiveOutputNameFolder or
            PureWindowsPath(
                archiveOutputNameFolder,
            ).name != archiveOutputNameFolder or
            archiveOutputNameFolder in {
                ".",
                "..",
            }
        ):

            return json.dumps(
                {
                    "Status" : "Invalid Output Folder Name",
                },
            )

        extracted_path = ensure_allowed_path(
            baseOutputPath / (
                archiveOutputNameFolder or
                Path(
                    archiveSourceFullPath,
                ).stem
            ),
        )

        if extracted_path.exists():

            return json.dumps(
                {
                    "success" : False,
                    "status" : "output_already_exists",
                    "output_path" : str(
                        extracted_path,
                    ),
                },
            )

        archiveExtractOutputPath = str(
            baseOutputPath,
        )

    except Exception as error:

        logger.warning(
            "Archive extraction path validation failed: %s",
            type(
                error,
            ).__name__,
        )

        return json.dumps(
            {
                "success" : False,
                "status" : "path_error",
                "error" : str(
                    error,
                ),
            },
        )

    try:

        archiveExtractor = ArchiveExtractor()

        extractorJSONResponse = archiveExtractor.extract(
            format = normalized_format,
            archiveSourceFullPath = archiveSourceFullPath,
            archiveExtractOutputPath = archiveExtractOutputPath,
            archiveOutputNameFolder = archiveOutputNameFolder,
            archivePassword = archivePassword,
        )

        result = json.loads(
            extractorJSONResponse,
        )

        extracted_path = Path(
            archiveExtractOutputPath,
        ) / (
            archiveOutputNameFolder or
            Path(
                archiveSourceFullPath,
            ).stem
        )

        entries = result if isinstance(
            result,
            list,
        ) else [
            result,
        ]

        reported_success = any(
            isinstance(
            entry,
            dict,
        ) and str(
            entry.get(
                "Status",
                entry.get(
                    "status",
                    "",
                ),
            ),
        ).casefold() in {
            "archive extracted",
            "success",
            "sent",
        }
            for entry in entries)

        if reported_success and not extracted_path.is_dir():

            return json.dumps(
                {
                    "success" : False,
                    "status" : "verification_failed",
                    "error" : "Extractor reported success, but the output directory was not created.",
                    "output_path" : str(
                        extracted_path,
                    ),
                },
            )

        failed_status = any(
            isinstance(
            entry,
            dict,
        )
            and "fail" in str(
            entry.get(
                "Status",
                entry.get(
                    "status",
                    "",
                ),
            ),
        ).casefold()
            for entry in entries)

        if (
            failed_status or
            not reported_success
        ) and extracted_path.exists():

            shutil.rmtree(
                extracted_path,
            )

        return extractorJSONResponse

    except Exception as error:

        logger.exception(
            "Archive extraction failed",
        )

        if "extracted_path" in locals() and extracted_path.is_dir():

            try:

                shutil.rmtree(
                    extracted_path,
                )

            except OSError:

                logger.exception(
                    "Could not clean partial archive extraction",
                )

        return json.dumps(
            {
                "success" : False,
                "status" : "failed",
                "error" : type(
                    error,
                ).__name__,
                "message" : str(
                    error,
                ),
            },
        )
