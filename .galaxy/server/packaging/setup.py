"""Build the shared standalone Galaxy server and CLI runtime bundle."""

import os
import sys
from pathlib import Path

import rich
from backports import zstd
from cx_Freeze import Executable, setup

PACKAGING_ROOT = Path(
    __file__,
).resolve().parent
BACKEND_ROOT = PACKAGING_ROOT.parent
PROJECT_ROOT = PACKAGING_ROOT.parents[2]
RUNTIME_ICON_ICO = BACKEND_ROOT / "source" / "assets" / "app_icon.ico"
OUTPUT_DIRECTORY = Path(
    os.environ.get(
        "GALAXY_SERVER_PACKAGE_OUTPUT",
        str(
            PROJECT_ROOT / "build" / "server-staging",
        ),
    ),
).resolve()
OUTPUT_DIRECTORY.parent.mkdir(
    parents = True,
    exist_ok = True,
)
RICH_UNICODE_DIRECTORY = Path(
    rich.__file__,
).resolve().parent / "_unicode_data"
BACKPORTS_ZSTD_DIRECTORY = Path(
    zstd.__file__,
).resolve().parent

build_exe_options = {
    "build_exe" : str(
        OUTPUT_DIRECTORY,
    ),
    # The frozen entry-point scripts live in packaging/, while application modules
    # such as main.py and server.py are rooted in the backend directory.
    "path" : [
        str(
            BACKEND_ROOT,
        ),
        *sys.path,
    ],
    "includes" : [
        "main",
    ],
    "include_files" : [
        (
            str(
                BACKEND_ROOT / "static",
            ),
            "static",
        ),
        (
            str(
                BACKEND_ROOT / "source" / "assets",
            ),
            "assets",
        ),
        (
            str(
                BACKPORTS_ZSTD_DIRECTORY,
            ),
            "lib/backports/zstd",
        ),
        *[(str(
            data_file,
        ), f"lib/rich/_unicode_data/{data_file.name}")
          for data_file in RICH_UNICODE_DIRECTORY.glob(
            "unicode*.py",
        )],
    ],
    "packages" : [
        "pydantic.deprecated",
        "setuptools._distutils",
        "uvicorn.lifespan",
        "uvicorn.loops",
        "uvicorn.protocols",
    ],
    "excludes" : [
        "tkinter",
        "unittest",
        "pydoc",
    ],
    "optimize" : 1,
    "include_msvcr" : sys.platform == "win32",
}

setup(
    name = "Galaxy AI Agent",
    description = "Galaxy AI Agent",
    version = "1.0.0",
    options = {
        "build_exe" : build_exe_options,
    },
    executables = [
        Executable(
            script = str(
                BACKEND_ROOT / "startGalaxy.py",
            ),
            target_name = "Galaxy Runtime",
            base = "console",
            icon = str(RUNTIME_ICON_ICO) if sys.platform == "win32" else None,
        ),
        Executable(
            script = str(
                PACKAGING_ROOT / "serverRuntime.py",
            ),
            target_name = "Galaxy Server",
            base = "console",
            icon = str(RUNTIME_ICON_ICO) if sys.platform == "win32" else None,
        ),
        Executable(
            script = str(
                PACKAGING_ROOT / "cliRuntime.py",
            ),
            target_name = "Galaxy CLI",
            base = "console",
            icon = str(RUNTIME_ICON_ICO) if sys.platform == "win32" else None,
        ),
    ],
)
