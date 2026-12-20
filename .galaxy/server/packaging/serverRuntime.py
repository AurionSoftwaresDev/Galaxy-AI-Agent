"""Frozen executable entry point for the FastAPI server child process."""

import uvicorn
from runtimeCompatibility import enableSetuptoolsDistutilsShim

enableSetuptoolsDistutilsShim()

from server import agentServer
from source.config.configs import getAgentServerRunningPort


def main() -> None:
    
    uvicorn.run(
        app = agentServer,
        host = "127.0.0.1",
        port = getAgentServerRunningPort(),
        log_level = "info",
    )


if __name__ == "__main__":
    
    main()
