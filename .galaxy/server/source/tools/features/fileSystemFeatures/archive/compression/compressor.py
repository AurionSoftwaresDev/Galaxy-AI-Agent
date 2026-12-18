import json
import os
from pathlib import Path, PureWindowsPath

from source.config.toolConfigurations.archiveExtractionConfig import (
    MAX_ARCHIVE_COMPRESS_MEMBERS,
    MAX_ARCHIVE_COMPRESS_SOURCE_BYTES,
)
from source.constants.archiveCompressorAllowedFormats import ARCHIVE_SUPPORTED_FORMATS
from source.tools.features.fileSystemFeatures.archive.compression.compressionRegistry import (
    COMPRESSORS_HANDLERS,
)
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


def _remove_partial_archive(path: Path | None) -> None:
    if path is None:
        return
    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.warning("Could not remove partial archive at %s", path)


class ArchiveCompressor:

    def __init__(self) -> None:
        
        logger.info("AI Agent Created New Archive Compressor")

    def compresss(
        self,
        sources : list[Path],
        format : str = ".zip",
        passwordProtected : dict[str,
                                object] | None = None,
        outputName : str = "archive.zip",
        outputPath : Path | None = None,
    ) -> str:
        
        archive_format = format.strip().casefold()
        
        if not archive_format.startswith("."):
            
            archive_format = f".{archive_format}"

        if archive_format not in ARCHIVE_SUPPORTED_FORMATS:
            
            return _result(
                False,
                "unsupported_format",
                format = archive_format,
                supported_formats = list(ARCHIVE_SUPPORTED_FORMATS),
            )

        if not sources:
            
            return _result(False, "no_sources")
        
        if len(sources) > 100:
            
            return _result(False, "too_many_sources", maximum_sources = 100)

        if not isinstance(outputName, str) or not outputName.strip() or len(outputName) > 240:
            
            return _result(False, "invalid_output_name", maximum_characters = 240)

        requested_name = outputName.strip()
        
        if (
            Path(requested_name).name != requested_name
            or PureWindowsPath(requested_name).name != requested_name
            or requested_name in {".",
                                  ".."}
        ):
            
            return _result(
                False,
                "invalid_output_name",
                reason = "Use a file name without a directory path."
            )

        existing_suffix = Path(requested_name).suffix.casefold()
        
        if existing_suffix in ARCHIVE_SUPPORTED_FORMATS and existing_suffix != archive_format:
            
            return _result(
                False,
                "format_extension_mismatch",
                requested_format = archive_format,
                output_name = requested_name,
            )
        
        if existing_suffix != archive_format:
            
            requested_name = f"{requested_name}{archive_format}"

        password_config = passwordProtected or {"Password" : None, "Protected" : False}
        
        is_password_protected = password_config.get("Protected") is True
        
        password = password_config.get("Password")
        
        if is_password_protected and (not isinstance(password, str) or not password):
            
            return _result(False, "password_required")
        
        if is_password_protected and archive_format == ".tar":
            
            return _result(
                False,
                "password_protection_unsupported",
                format = archive_format,
                message = "TAR does not support password encryption in this tool.",
            )
        if is_password_protected and archive_format == ".rar":
            return _result(
                False,
                "password_protection_unsupported",
                format=archive_format,
                message="RAR password arguments can expose the password to other local processes.",
            )

        archive_dir : Path | None = None
        
        archive_path : Path | None = None

        try:
            
            safe_sources = [ensure_allowed_path(source) for source in sources]
            
            if any(
                not source.exists() or not (source.is_file() or source.is_dir())
                for source in safe_sources
            ):
                
                return _result(False, "source_not_found_or_unsupported")

            member_count = 0
            source_bytes = 0
            for source in safe_sources:
                if source.is_file():
                    candidate_files = [source]
                else:
                    candidate_files = []
                    for root, directories, files in os.walk(source, followlinks=False):
                        directories[:] = [
                            name for name in directories
                            if not (Path(root) / name).is_symlink()
                        ]
                        candidate_files.extend(
                            Path(root) / name for name in files
                            if not (Path(root) / name).is_symlink()
                        )
                for candidate in candidate_files:
                    member_count += 1
                    source_bytes += candidate.stat().st_size
                    if member_count > MAX_ARCHIVE_COMPRESS_MEMBERS:
                        return _result(
                            False,
                            "too_many_archive_members",
                            maximum_members=MAX_ARCHIVE_COMPRESS_MEMBERS,
                        )
                    if source_bytes > MAX_ARCHIVE_COMPRESS_SOURCE_BYTES:
                        return _result(
                            False,
                            "source_data_too_large",
                            maximum_bytes=MAX_ARCHIVE_COMPRESS_SOURCE_BYTES,
                        )

            archive_dir = ensure_allowed_path(outputPath or Path.cwd())
            
            if not archive_dir.is_dir():
                
                return _result(False, "output_directory_not_found", path = str(archive_dir))

            archive_path = ensure_allowed_path(archive_dir / requested_name)
            
            for source in safe_sources:
                
                if source.is_dir() and archive_path != source and source in archive_path.parents:
                    
                    return _result(
                        False,
                        "output_inside_source",
                        source = str(source),
                        output_path = str(archive_path),
                    )

            if archive_path.exists():
                
                return _result(False, "output_already_exists", path = str(archive_path))

            handler = COMPRESSORS_HANDLERS[archive_format]
            
            handler_response = handler(
                sources = safe_sources,
                passwordProtected = password_config,
                outputName = requested_name,
                outputPath = str(archive_path),
            )

            try:
                
                parsed_response = json.loads(handler_response)
            
            except (TypeError, json.JSONDecodeError):
                
                parsed_response = None

            if isinstance(parsed_response, list) and parsed_response:
                
                status_value = str(parsed_response[0].get("Status", "")).casefold()
                
                if status_value.startswith("failed"):
                    _remove_partial_archive(archive_path)
                    
                    return _result(
                        False,
                        "compression_failed",
                        format = archive_format,
                        archive_path = str(archive_path),
                        details = parsed_response[0],
                    )

            if archive_path.is_file() and archive_path.stat().st_size > 0:
                
                logger.info('AI Agent Created "%s" Archive At "%s"', archive_format, archive_path)
                
                return _result(
                    True,
                    "created",
                    format = archive_format,
                    archive_name = requested_name,
                    archive_path = str(archive_path),
                    source_count = len(safe_sources),
                    verified = True,
                )

            return _result(
                False,
                "verification_failed",
                format = archive_format,
                archive_path = str(archive_path),
                message = "Compressor did not create the expected archive file.",
            )
        
        except PermissionError as error:

            _remove_partial_archive(archive_path)
            
            return _result(
                False,
                "path_not_allowed_or_permission_denied",
                error = str(error),
            )
        
        except (OSError, KeyError, ValueError, TypeError) as error:

            _remove_partial_archive(archive_path)
            
            logger.exception("Archive compression failed")
            
            return _result(
                False,
                "compression_failed",
                format = archive_format,
                archive_path = str(archive_path) if archive_path else None,
                error = type(error).__name__,
                message = str(error),
            )
        
        except Exception as error:

            _remove_partial_archive(archive_path)
            
            logger.exception("Unexpected archive compression error")
            
            return _result(
                False,
                "unexpected_error",
                archive_path = str(archive_path) if archive_path else None,
                error = type(error).__name__,
            )
