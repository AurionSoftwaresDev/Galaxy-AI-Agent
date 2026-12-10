import json
from pathlib import Path
from typing import Literal

from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger


def createFile(
        path : str, 
        fileName : str, 
        content : str,
        mode : Literal[
            "w", 
            "a", 
            "x", 
            "r+", 
            "x+", 
            "w+"
        ]
    ) -> str:

    logger.info("AI Agent Called create_file Tool...")

    if len(content) > 1_048_576:
        return json.dumps({"Status": "Content Too Large", "Maximum Characters": 1_048_576})

    fullPath = ensure_allowed_path(Path(path) / fileName)

    if fullPath.is_file():

        return json.dumps(obj =[
            {
                "Status": "Already Exits",
                "Path": str(fullPath),
                "Write Mode": mode,
                "File Name": fileName
            }
        ], indent = 4)

    fullPath.parent.mkdir(parents = True, exist_ok = True)

    with open(file = fullPath, mode = mode, encoding = "utf-8") as file:

        file.write(content)

    logger.info("AI Agent Successfully Created! File")

    return json.dumps(obj = [
        {
            "Status": "Created",
            "Path": str(fullPath),
            "Write Mode": mode,
            "File Name": fileName
        }
    ], indent = 4)

