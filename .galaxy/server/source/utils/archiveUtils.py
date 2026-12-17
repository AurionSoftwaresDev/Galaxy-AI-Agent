import os
import shutil
import sys
from pathlib import Path, PurePosixPath, PureWindowsPath

from source.config.toolConfigurations.archiveExtractionConfig import (
    MAX_ARCHIVE_MEMBERS,
    MAX_ARCHIVE_UNPACKED_BYTES,
)
from source.utils.logger import logger


def findCompressorRarEngine():

    if shutil.which(cmd = "rar"): 

        return "rar"

    currentPlatform = sys.platform
    backendDirectory = os.path.dirname(os.path.abspath(__file__))
    localRarPath = os.path.join(backendDirectory, "rar_engine")

    if currentPlatform == "win32":

        commonWindowsPath = r"C:\Program Files\WinRAR\rar.exe"

        if os.path.exists(path = commonWindowsPath):

            return commonWindowsPath

    localBin = os.path.join(localRarPath, "rar.exe" if currentPlatform == "win32" else "rar")

    if os.path.exists(localBin):

        return localBin

    logger.warning("RAR compression is unavailable: install a RAR utility to enable it.")
    return None
                
def validatePathLastName(outputPath : str, outputName : str) -> str:

    outputPathNameIndex = len(outputPath.split("/")) - 1
    
    extractFileNameFromPath = outputPath.split("/")[outputPathNameIndex]

    if outputName.lower() == extractFileNameFromPath.lower() and outputPath == extractFileNameFromPath:

        fixedPrefixOutputPath : list = outputPath.split("/")

        fixedPrefixOutputPath[outputPathNameIndex] = outputName

        fixedPath = Path("/".join(fixedPrefixOutputPath))

        return str(fixedPath)

    return outputPath

def extractPasswordData(passwordProtectedObject : dict[str, bool]) -> list[str | bool]:

    useEncryption = ((len(passwordProtectedObject["Password"]) > 1) if passwordProtectedObject["Protected"] == True else False)

    userArchivePassword = passwordProtectedObject["Password"]

    return [
        useEncryption,
        userArchivePassword
    ]


def findExtractorRarEngine():

    if shutil.which("unrar"): 

        return "unrar"
        
    if sys.platform != "win32" and shutil.which("rar"):

        return "rar"

    currentPlatform = sys.platform

    backendDirectory = os.path.dirname(os.path.abspath(__file__))

    localRarPath = os.path.join(backendDirectory, "rar_engine")

    if currentPlatform == "win32":

        commonWindowsPaths = [
            r"C:\Program Files\WinRAR\UnRAR.exe",
            r"C:\Program Files (x86)\WinRAR\UnRAR.exe"
        ]

        for path in commonWindowsPaths:

            if os.path.exists(path):

                return path

    localBinName = "UnRAR.exe" if currentPlatform == "win32" else "unrar"

    localBin = os.path.join(localRarPath, localBinName)

    if os.path.exists(localBin):

        return localBin

    logger.warning("RAR extraction is unavailable: install an UnRAR utility to enable it.")
    return None

def extractNameOrPath(
        archiveOutputNameFolder : str, 
        archiveSourceFullPath : str, 
        archiveExtractOutputPath : str
    ):

    if archiveOutputNameFolder == None or archiveOutputNameFolder == "":

        archiveOutputNameFolder = Path(archiveSourceFullPath).stem

    archiveExtractOutputPath = os.path.join(archiveExtractOutputPath, archiveOutputNameFolder)

    return [
        archiveOutputNameFolder,
        archiveExtractOutputPath
    ]
def _validate_archive_member_names(names : list[str], destination : str) -> None:
    
    if len(names) > MAX_ARCHIVE_MEMBERS:
        
        raise ValueError(f"Archive contains more than {MAX_ARCHIVE_MEMBERS} entries.")
    
    root = os.path.realpath(destination)
    
    for name in names:
        
        posix_name = PurePosixPath(name)
        
        windows_name = PureWindowsPath(name)
        
        if (
            posix_name.is_absolute() or windows_name.is_absolute() or ".." in posix_name.parts
            or ".." in windows_name.parts or windows_name.drive or ":" in name
        ):
            
            raise ValueError(f"Unsafe archive entry path: {name}")
        
        target = os.path.realpath(os.path.join(root, name))
        
        if os.path.commonpath((root, target)) != root:
            
            raise ValueError(f"Archive entry escapes the destination: {name}")


def _validate_unpacked_size(sizes : list[int]) -> None:
    
    if any(size < 0 or size > MAX_ARCHIVE_UNPACKED_BYTES for size in sizes):
        
        max_megabytes = MAX_ARCHIVE_UNPACKED_BYTES // (1024 * 1024)
        
        raise ValueError(f"An archive entry exceeds the {max_megabytes} MB extraction limit.")
    
    if sum(sizes) > MAX_ARCHIVE_UNPACKED_BYTES:
        
        max_megabytes = MAX_ARCHIVE_UNPACKED_BYTES // (1024 * 1024)
        
        raise ValueError(f"Archive exceeds the {max_megabytes} MB total extraction limit.")


def _is_symlink(info) -> bool:
    
    value = getattr(info, "is_symlink", False)
    
    return bool(value() if callable(value) else value)

