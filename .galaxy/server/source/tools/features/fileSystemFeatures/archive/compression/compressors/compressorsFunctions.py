import json
import os
import subprocess
import tarfile
from pathlib import Path

import py7zr
import pyzipper

from source.utils.archiveUtils import (
    extractPasswordData,
    findCompressorRarEngine,
)
from source.utils.logger import logger


def zipCompressor(
        sources : list[Path], 
        passwordProtected : dict[str, bool],
        outputName : str,
        outputPath : str
    ) -> str:

    useEncryption, userArchivePassword = extractPasswordData(
        passwordProtectedObject = passwordProtected
    )

    encryptionType = pyzipper.r.WZ_AES if useEncryption else pyzipper.WZ_NONE

    with pyzipper.AESZipFile(outputPath, "w", compression = pyzipper.ZIP_DEFLATED, encryption = encryptionType) as archiveFolder:

        if useEncryption:

            archiveFolder.pwd = userArchivePassword.encode("utf-8")

        for source in sources:

            sourcePath = os.path.abspath(source)

            if os.path.isdir(sourcePath):

                baseDirectory = os.path.dirname(sourcePath)

                for root, directories, files in os.walk(sourcePath, followlinks = False):

                    directories[:] = [
                        name for name in directories
                        if not os.path.islink(os.path.join(root, name))
                    ]

                    for file in files:

                        fullPath = os.path.join(root, file)

                        if os.path.islink(fullPath):
                            continue

                        archiveFolder.write(fullPath, arcname=os.path.relpath(fullPath, baseDirectory))

            elif os.path.isfile(sourcePath):

                archiveFolder.write(sourcePath, arcname=os.path.basename(sourcePath))

    return json.dumps(
        obj = [
            {
                "Status": "Archived Created",
                "Format": ".zip",
                "Archive Name": outputName,
                "Archive Created Path": str(object = outputPath),
                "Archive Sources": sources
            }
        ], indent = 4
    )

def tarCompressor(
        sources : list[Path], 
        passwordProtected : dict[str, bool],
        outputName : str,
        outputPath : str    
    ) -> str:

     with tarfile.open(name = outputPath, mode = "w") as tarArchiveFolder:
    
        for source in sources:
    
            sourcePath = os.path.abspath(source)
    
            if os.path.isdir(sourcePath) or os.path.isfile(sourcePath):
    
                tarArchiveFolder.add(
                    sourcePath,
                    arcname=os.path.basename(sourcePath),
                    filter=lambda info: None if info.issym() or info.islnk() else info,
                )

     return json.dumps(
         obj = [
             {
                "Status": "Archive Created",
                "Archive Path": str(object = outputPath),
                "Archive Name": outputName,
                "Format": ".tar",
                "Source Path To Create Archive": sources,
             }
         ], indent = 4
     )

def ZzCompressor(
        sources : list[Path], 
        passwordProtected : dict[str, bool],
        outputName : str,
        outputPath : str    
    ) -> str:

    useEncryption, userArchivePassword = extractPasswordData(
        passwordProtectedObject = passwordProtected
    )

    archivePassword = userArchivePassword if useEncryption else None

    with py7zr.SevenZipFile(file = outputPath, mode = "w", password = archivePassword) as py7zArchiveFile:

        for sourcePath in sources:

             if os.path.isdir(sourcePath):

                baseDirectory = os.path.dirname(sourcePath)

                for root, directories, files in os.walk(sourcePath, followlinks = False):

                    directories[:] = [
                        name for name in directories
                        if not os.path.islink(os.path.join(root, name))
                    ]

                    for file in files:

                        fullPath = os.path.join(root, file)

                        if os.path.islink(fullPath):
                            continue

                        relative_path = os.path.relpath(path = fullPath, start = baseDirectory)

                        py7zArchiveFile.write(file = fullPath, arcname=relative_path)
                        
             elif os.path.isfile(sourcePath):

                py7zArchiveFile.write(file = sourcePath, arcname = os.path.basename(p = sourcePath))

    return json.dumps(
        obj = [
            {
                "Status": "Archive Created",
                "Archive Path": str(object = outputPath),
                "Archive Name": outputName,
                "Format": ".7z",
                "Source Path To Create Archive": sources,
            }
        ], indent = 4
    )

def rarCompressor(
        sources : list[Path], 
        passwordProtected : dict[str, bool],
        outputName : str,
        outputPath : str    
    ) -> str:

    useEncryption, userArchivePassword = extractPasswordData(
        passwordProtectedObject = passwordProtected
    )

    rarExecutable = findCompressorRarEngine()

    if rarExecutable:

        absoluteSources = [os.path.abspath(path = sourcePath) for sourcePath in sources]

        cmd = [rarExecutable, "a", "-ep1"]

        if useEncryption and userArchivePassword:
            cmd.append(f"-hp{userArchivePassword}")
            
        cmd.append(outputPath)
        cmd.extend(absoluteSources)

        process = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )

        if process.returncode != 0:

            logger.error("RAR generation failed: %s", process.stderr[:2_000])

            return json.dumps(
                obj = [
                    {
                        "Status": "Failed To Create Archive",
                        "Reason Why It's Failed": f"Exception: { process.stderr }",
                        "Archive Path": str(object = outputPath),
                        "Archive Name": outputName,
                        "Format": ".rar",
                        "Source Path To Create Archive": sources,
                    }
                ], indent = 4
            )

        return json.dumps(
            obj = [
                {
                    "Status": "Archive Created",
                    "Archive Path": str(object = outputPath),
                    "Archive Name": outputName,
                    "Format": ".rar",
                    "Source Path To Create Archive": sources,
                }
            ], indent = 4
        )            
    
    else:

        return json.dumps(
            obj=[{
                "Status": "Failed To Create Archive",
                "Reason Why It's Failed": "RAR engine is not installed.",
                "Archive Path": outputPath,
                "Archive Name": outputName,
                "Format": ".rar",
            }],
            indent=4,
        )
    
