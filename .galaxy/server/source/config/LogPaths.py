import sys
from pathlib import Path

from source.config.RootPaths import BACKEND_PATH

RUNTIME_DATA_PATH : Path = (
    BACKEND_PATH
    if getattr(sys, "frozen", False)
    else BACKEND_PATH.parents[1] / "build" / "server"
)
AGENT_LOGS_PATH : Path = RUNTIME_DATA_PATH / "logs" / "agentLogs"
SERVER_LOGS_PATH : Path = RUNTIME_DATA_PATH / "logs" / "serverLogs"
SERVER_PID_STORE_FILE_NAME : str = "server.pid"
EXECUTABLE_PATH : Path = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else BACKEND_PATH.parents[1] / "build" / "server"
)
LOGS_PATH : Path = RUNTIME_DATA_PATH / "logs"
