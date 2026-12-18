import json
from pathlib import Path
from typing import Literal

from source.config.toolConfigurations.fileSystemConfig import (
    FILESYSTEM_TREE_MAX_DEPTH,
    FILESYSTEM_TREE_MAX_ENTRIES,
    FILESYSTEM_TREE_MAX_OUTPUT_CHARACTERS,
)
from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger


def _createDictTree(
    path : str,
    depth : int = 0,
    counter : list[int] | None = None,
) -> dict[str,
          object]:

    rootPath = Path(path)

    if counter is None:

        counter = [0]

    if counter[0] >= FILESYSTEM_TREE_MAX_ENTRIES:

        return {"truncated" : True}

    counter[0] += 1

    if rootPath.is_symlink():

        return {
            "name" : rootPath.name,
            "rootPath" : str(object = rootPath),
            "type" : "symlink",
            "traversed" : False,
        }

    if rootPath.is_file():

        return {
            "name" : rootPath.name, 
            "rootPath" : str(object = rootPath), 
            "type" : "file"
        }

    if rootPath.is_dir():

        if depth >= FILESYSTEM_TREE_MAX_DEPTH:

            return {
                "name" : rootPath.name,
                "rootPath" : str(object = rootPath),
                "type" : "directory",
                "children" : [],
                "truncated" : True,
            }

        children = []

        try:

            for item in sorted(rootPath.iterdir(), key = lambda entry: entry.name.casefold()):

                if counter[0] >= FILESYSTEM_TREE_MAX_ENTRIES:

                    children.append({"truncated" : True})

                    break

                children.append(_createDictTree(item, depth + 1, counter))
        
        except OSError as error:

            return {
                "name" : rootPath.name,
                "path" : str(rootPath),
                "type" : "directory",
                "children" : [],
                "error" : "Permission denied" if isinstance(
                error,
                PermissionError
                ) else type(error).__name__,
            }

        return {
            "name" : rootPath.name,
            "rootPath" : str(object = rootPath),
            "type" : "directory",
            "children" : children
        }

    return {"name" : rootPath.name, "rootPath" : str(rootPath), "type" : "unknown"}


def _createRealTree(path : Path) -> str:

    tree_data = _createDictTree(path = path)

    lines = [str(tree_data.get("name", path))]

    def append_children(node : dict[str, object], prefix : str = "") -> None:

        children = node.get("children", [])

        if not isinstance(children, list):

            return

        for index, child in enumerate(children):

            if not isinstance(child, dict):

                continue

            is_last = index == len(children) - 1

            connector = "└── " if is_last else "├── "

            child_name = str(child.get("name", "…"))

            child_type = child.get("type")

            suffix = " [symlink; not followed]" if child_type == "symlink" else ""

            if child.get("truncated"):

                suffix += " [truncated]"

            if child.get("error"):

                suffix += f" [{child['error']}]"

            lines.append(f"{prefix}{connector}{child_name}{suffix}")

            if child_type == "directory":

                append_children(child, prefix + ("    " if is_last else "│   "))

    append_children(tree_data)

    tree = "\n".join(lines)

    if len(tree) > FILESYSTEM_TREE_MAX_OUTPUT_CHARACTERS:

        return tree[:FILESYSTEM_TREE_MAX_OUTPUT_CHARACTERS] + "\n[Output truncated]"

    return tree


def buildTree(
    depth : int = 0,
    counter : list[int] | None = None,
    path : Path | None = None,
    type : Literal[
        "COMMAND",
        "JSON"
    ] = "JSON"
) -> str:

    logger.info("AI Agent Called build_file_system_tree Tool...")

    try:

        path = ensure_allowed_path(path)
    
    except (PermissionError, OSError, ValueError, TypeError) as error:

        return json.dumps(
            obj = {
                "success" : False, 
                "status" : "path_not_allowed", 
                "error" : str(object = error)
            }
        )

    if not path.exists():

        return json.dumps(
            obj = {
                "success" : False,
                "status" : "path_not_found",
                "path" : str(object = path)
            },
            indent = 2,
        )

    if type.lower() == "json":

        dictTreeResponse : dict[
            str,
            object
        ] = _createDictTree(
                path = path,
                depth = depth,
                counter = counter,
        )

        JSONConvertedTreeResponse : str = json.dumps(obj = dictTreeResponse, indent = 4)

        return JSONConvertedTreeResponse

    elif type.lower() == "command":

        commandRealTreeResponse : str = _createRealTree(path = path)

        return commandRealTreeResponse

    return json.dumps(
        obj = [
            {
                "Error" : "You Are Choose Wrong Mode!",
                "Modes" : [
                    "COMMAND",
                    "JSON(Default Selected)"
                ]
            }
        ],
        indent = 4
    )
