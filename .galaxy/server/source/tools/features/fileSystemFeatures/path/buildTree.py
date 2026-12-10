import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Literal

from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger


def _createDictTree(
        path: str,
        depth: int = 0,
        counter: list[int] | None = None,
    ) -> dict[str, str | bool | list[str]]:

    MAX_ENTRIES = 200

    rootPath = Path(path)

    if counter is None:

        counter = [0]

    if counter[0] >= MAX_ENTRIES:
        return {
            "truncated": True
        }

    counter[0] += 1

    if rootPath.is_file():

        return {
            "name": rootPath.name,
            "rootPath": str(rootPath),
            "type": "file"
        }

    if rootPath.is_dir():

        children = []

        try:

            for item in rootPath.iterdir():

                if counter[0] >= MAX_ENTRIES:

                    break

                children.append(
                    _createDictTree(
                        item,
                        depth + 1,
                        counter
                    )
                )

        except PermissionError:

            return {
                "name": rootPath.name,
                "path": str(rootPath),
                "type": "directory",
                "children": [],
                "error": "Permission denied"
            }

        return {
            "name": rootPath.name,
            "rootPath": str(rootPath),
            "type": "directory",
            "children": children
        }

    return {
        "name": rootPath.name,
        "rootPath": str(rootPath),
        "type": "unknown"
    }


def _createRealTree(path : Path):

    rootPath = Path(path)

    if sys.platform == "win32":

        cmd = f'tree "{os.path.abspath(rootPath)}" /F /Ap'

        useShell = True

    else:

        cmd = ["tree", os.path.abspath(rootPath)]
        useShell = False

    try:

        process = subprocess.run(
            args = cmd,
            capture_output=True,
            text = True,
            shell = useShell,
            check = True,
            encoding = "utf-8",
            errors = "ignore",
            timeout = 30
        )

        tree = process.stdout

    except subprocess.TimeoutExpired:

        tree = "Warning: Execution Stopped: Folder structure too heavy (Timeout expired)."

    except subprocess.CalledProcessError as e:

        tree = f"Error executing tree command:\n{e.stderr}"

    except FileNotFoundError:

        tree = "Environment Error: 'tree' utility package not installed on this host OS."

    except Exception as unexpectedException:

        tree = f"Unexpected automation error: {unexpectedException!s}"

    return tree

def buildTree(
        depth: int = 0,
        counter: list[int] | None = None,
        path: Path | None = None,
        type : Literal["COMMAND", "JSON"] = "JSON"
    ) -> str:

    logger.info("AI Agent Called build_file_system_tree Tool...")

    try:
        path = ensure_allowed_path(path)
    except PermissionError as error:
        return json.dumps({"Status": "Path Not Allowed", "Error": str(error)})

    if not os.path.exists(path = path):

        return json.dumps(
            obj = [
                {
                    "Status": "Faild To Create File System Tree",
                    "Reason": f"Your \"{ path }\" Doen't Exists"
                }
            ]
        )

    if type.lower() == "json":

        dictTreeResponse : dict[str, str | bool | list[str]] = _createDictTree(
            path         = path,
            depth        = depth,
            counter      = counter,
        )

        JSONConvertedTreeResponse : str = json.dumps(obj = dictTreeResponse, indent = 4)

        return JSONConvertedTreeResponse

    elif type.lower() == "command":

        commandRealTreeResponse : str = _createRealTree(path = path)

        return commandRealTreeResponse

    return json.dumps(
        obj = [
            {
                "Error": "You Are Choose Wrong Mode!",
                "Modes": [
                    "COMMAND",
                    "JSON(Default Selected)"
                ]
            }
        ], indent = 4
    )
