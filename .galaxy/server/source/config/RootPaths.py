import sys
from pathlib import Path

ROOT_PATH = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[2]
)
BACKEND_PATH = ROOT_PATH
ICON_PATH  = f"{BACKEND_PATH}/assets/app_icon.png"
WINDOW_ICON_PATH = f"{BACKEND_PATH}/assets/app_icon.ico"
