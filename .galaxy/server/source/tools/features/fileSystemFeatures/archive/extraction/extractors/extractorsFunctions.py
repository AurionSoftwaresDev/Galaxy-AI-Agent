import json
import os
import stat
import tarfile
from pathlib import PurePosixPath, PureWindowsPath

import py7zr
import pyzipper
import rarfile

from source.utils.archiveUtils import extractNameOrPath, findExtractorRarEngine
from source.utils.logger import logger

_MAX_ARCHIVE_MEMBERS = 2_000
_MAX_UNPACKED_BYTES = 512 * 1024 * 1024


def _validate_archive_member_names(names: list[str], destination: str) -> None:
    if len(names) > _MAX_ARCHIVE_MEMBERS:
        raise ValueError(f"Archive contains more than {_MAX_ARCHIVE_MEMBERS} entries.")
    root = os.path.realpath(destination)
    for name in names:
        posix_name = PurePosixPath(name)
        windows_name = PureWindowsPath(name)
        if (
            posix_name.is_absolute()
            or windows_name.is_absolute()
            or ".." in posix_name.parts
            or ".." in windows_name.parts
            or windows_name.drive
            or ":" in name
        ):
            raise ValueError(f"Unsafe archive entry path: {name}")
        target = os.path.realpath(os.path.join(root, name))
        if os.path.commonpath((root, target)) != root:
            raise ValueError(f"Archive entry escapes the destination: {name}")


def _validate_unpacked_size(sizes: list[int]) -> None:
    if any(size < 0 or size > _MAX_UNPACKED_BYTES for size in sizes):
        raise ValueError("An archive entry exceeds the 512 MB extraction limit.")
    if sum(sizes) > _MAX_UNPACKED_BYTES:
        raise ValueError("Archive exceeds the 512 MB total extraction limit.")


def _is_symlink(info) -> bool:
    value = getattr(info, "is_symlink", False)
    return bool(value() if callable(value) else value)


def zipExtractor(
        archiveSourceFullPath : str,
        archiveExtractOutputPath : str,
        archiveOutputNameFolder : str | None = None,
        archivePassword : str | None = None,
    ) -> str:

    archiveOutputNameFolder, archiveExtractOutputPath = extractNameOrPath(
        archiveSourceFullPath    = archiveSourceFullPath,
        archiveExtractOutputPath = archiveExtractOutputPath,
        archiveOutputNameFolder  = archiveOutputNameFolder
    )

    with pyzipper.AESZipFile(file = archiveSourceFullPath, mode = "r") as zipRef:

        zip_infos = zipRef.infolist()
        _validate_archive_member_names([info.filename for info in zip_infos], archiveExtractOutputPath)
        _validate_unpacked_size([info.file_size for info in zip_infos])
        if any(stat.S_ISLNK(info.external_attr >> 16) for info in zip_infos):
            raise ValueError("Symbolic links in ZIP archives are not allowed.")

        isEncrypted = any(info.flag_bits & 0x1 for info in zipRef.infolist())
        
        if isEncrypted:

            if archivePassword == None or archivePassword == "":
                return json.dumps(
                    obj = [
                        {
                            "Status": "Faild To Extract Archive",
                            "Archive Type": ".zip",
                            "Reason": f"This Archive '{ archiveSourceFullPath }' Password Protected But You Are Not Provided Any Password."
                        }
                    ], indent = 4
                )

            try:

                byteConvertedPassword : bytes = archivePassword.encode("utf-8")

                zipRef.extractall(path = archiveExtractOutputPath, pwd = byteConvertedPassword)

                logger.info(f"AI Agent Successfully Extracted .zip \"{ archiveSourceFullPath }\" At : \"{ archiveExtractOutputPath }\"")

                return json.dumps(
                    obj = [
                        {
                            "Status": "Archive Extracted",
                            "Archive Type": ".zip",
                            "Password Protected": True,
                            "Archive Output Name": archiveOutputNameFolder,
                            "Archive Extracted Path": archiveExtractOutputPath,
                            "Archive Source Path": archiveSourceFullPath
                        }
                    ], indent = 4
                )

            except RuntimeError as runtimeException:

                logger.exception(f"AI Agent Failed To Extract .zip \"{ archiveSourceFullPath }\"")

                return json.dumps(
                    obj = [
                        {   
                            "Status": "Archive Password Wrong",
                            "Archive Type": ".zip",
                            "Archive Source Path": archiveSourceFullPath,
                            "Exception": str(object = runtimeException)
                        }
                    ], indent = 4
                )
        else:

            logger.info(f"Archive Is Without Password\"{ archiveSourceFullPath }\" Extracting....")

            zipRef.extractall(path = archiveExtractOutputPath)

            logger.info(f"\"{ archiveSourceFullPath }\" Archive Extracted! At : \"{ archiveExtractOutputPath }\"")

            return json.dumps(
                obj = [
                    {
                        "Status": "Archive Extracted",
                        "Archive Type": ".zip",
                        "Password Protected": False,
                        "Archive Output Name": archiveOutputNameFolder,
                        "Archive Extracted Path": archiveExtractOutputPath,
                        "Archive Source Path": archiveSourceFullPath
                    }
                ], indent = 4
            )

def tarExtractor(
        archiveSourceFullPath : str,
        archiveExtractOutputPath : str,
        archiveOutputNameFolder : str | None = None,
        archivePassword : str | None = None,
    ) -> str:

    archiveOutputNameFolder, archiveExtractOutputPath = extractNameOrPath(
        archiveSourceFullPath    = archiveSourceFullPath,
        archiveExtractOutputPath = archiveExtractOutputPath,
        archiveOutputNameFolder  = archiveOutputNameFolder
    )

    with tarfile.open(name = archiveSourceFullPath, mode = "r:*") as tarRef:
        members = tarRef.getmembers()
        _validate_archive_member_names([member.name for member in members], archiveExtractOutputPath)
        _validate_unpacked_size([member.size for member in members])
        if any(member.issym() or member.islnk() or member.isdev() for member in members):
            raise ValueError("Links and device entries in TAR archives are not allowed.")
        tarRef.extractall(path=archiveExtractOutputPath, members=members)
            
    return json.dumps(
        obj = [
            {
                "Status": "Archive Extracted",
                "Archive Type": ".tar",
                "Password Protected": False,
                "Archive Output Name": archiveOutputNameFolder,
                "Archive Extracted Path": archiveExtractOutputPath,
                "Archive Source Path": archiveSourceFullPath
            }   
        ], indent = 4
    )

def ZzExtractor(
        archiveSourceFullPath : str,
        archiveExtractOutputPath : str,
        archiveOutputNameFolder : str | None = None,
        archivePassword : str | None = None,
    ) -> str:

    archiveOutputNameFolder, archiveExtractOutputPath = extractNameOrPath(
        archiveSourceFullPath    = archiveSourceFullPath,
        archiveExtractOutputPath = archiveExtractOutputPath,
        archiveOutputNameFolder  = archiveOutputNameFolder
    )

    passwordString = archivePassword if archivePassword else None

    try:

        with py7zr.SevenZipFile(file = archiveSourceFullPath, mode = "r", password = passwordString) as archiveRef:

            seven_zip_infos = archiveRef.list()
            _validate_archive_member_names([info.filename for info in seven_zip_infos], archiveExtractOutputPath)
            _validate_unpacked_size([info.uncompressed for info in seven_zip_infos])
            if any(_is_symlink(info) for info in seven_zip_infos):
                raise ValueError("Symbolic links in 7z archives are not allowed.")

            archiveRef.extractall(path=archiveExtractOutputPath)
            
        return json.dumps(
            obj = [
                {
                    "Status": "Archive Extracted",
                    "Archive Type": ".7z",
                    "Password Protected": archiveRef.needs_password(),
                    "Archive Output Name": archiveOutputNameFolder,
                    "Archive Extracted Path": archiveExtractOutputPath,
                    "Archive Source Path": archiveSourceFullPath               
                }
            ], indent = 4
        )

    except py7zr.exceptions.PasswordRequired:

        return json.dumps(
            obj = [
                {
                    "Status": "Failed To Extract Archive",
                    "Archive Type": ".7z",
                    "Password Protected": True,
                    "Archive Source Path": archiveSourceFullPath, 
                    "Error": "Password Required"
                }
            ], indent = 4
        ) 
        
    except py7zr.exceptions.Bad7zFile:

        return json.dumps(
            obj = [
                {
                    "Status": "Failed To Extract Archive",
                    "Archive Type": ".7z",
                    "Password Protected": True,
                    "Archive Source Path": archiveSourceFullPath, 
                    "Error": "Bad Request. Wrong Password OR Corrupted .7z File."
                }
            ], indent = 4
        ) 
                
def rarExtractor(
        archiveSourceFullPath : str,
        archiveExtractOutputPath : str,
        archiveOutputNameFolder : str | None = None,
        archivePassword : str | None = None,
    ) -> str:


    rarEngine = findExtractorRarEngine()

    if not rarEngine:

        return json.dumps(
            obj = [
                {
                    "Status": "Failed To Extract Archive",
                    "Archive Type": ".rar",
                    "Archive Source Path": archiveSourceFullPath, 
                    "Error": "UnRar, WinRar Engine Not Found."
                }
            ], indent = 4
        )

    rarfile.UNRAR_TOOL = rarEngine

    try:

        with rarfile.RarFile(file = archiveSourceFullPath, mode = "r") as archiveRef:

            rar_infos = archiveRef.infolist()
            _validate_archive_member_names([item.filename for item in rar_infos], archiveExtractOutputPath)
            _validate_unpacked_size([item.file_size for item in rar_infos])
            if any(_is_symlink(item) for item in rar_infos):
                raise ValueError("Symbolic links in RAR archives are not allowed.")

            if archiveRef.needs_password():

                if not archivePassword:
                    
                    return json.dumps(
                        obj = [
                            {
                                "Status": "Faild To Extract Archive",
                                "Archive Type": ".rar",
                                'Password Protected': True,
                                "Reason": f"This Archive '{ archiveSourceFullPath }' Password Protected But You Are Not Provided Any Password."
                            }
                        ], indent = 4
                    )
                    
                archiveRef.setpassword(pwd = archivePassword)
                
            archiveRef.extractall(path = archiveExtractOutputPath)

        return json.dumps(
            obj= [
                {
                    "Status": "Archive Extracted",
                    "Archive Type": ".rar",
                    "Password Protected": archiveRef.needs_password(),
                    "Archive Output Name": archiveOutputNameFolder,
                    "Archive Extracted Path": archiveExtractOutputPath,
                    "Archive Source Path": archiveSourceFullPath   
                }
            ], indent = 4
        )
        
    except Exception as unexpectedException:

        return json.dumps(
            obj = [
                {
                    "Status": "Failed To Extract Archive",
                    "Archive Source Path": archiveSourceFullPath,
                    "Exception": str(object = unexpectedException)
                }
            ]
        )
