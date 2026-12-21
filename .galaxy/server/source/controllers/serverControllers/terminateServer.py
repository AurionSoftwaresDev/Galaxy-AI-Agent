import os
import signal
import time

import psutil
from fastapi import BackgroundTasks, Response, status

from source.utils.logger import logger


def _terminateCurrentServer(
    serverPID : int,
) -> None:

    # Let FastAPI finish the response before signalling the process that serves it.
    time.sleep(
        0.35,
    )

    try:

        os.kill(
            serverPID,
            signal.SIGTERM,
        )

    except (
        OSError, 
        ProcessLookupError
    ):

        try:

            psutil.Process(
                pid = serverPID,
            ).terminate()

        except (psutil.NoSuchProcess, psutil.AccessDenied):

            logger.info(
                "Galaxy server process %s was already stopped.",
                serverPID,
            )


def terminateServer(
    response : Response,
    background_tasks : BackgroundTasks,
) -> dict[
    str,
    int | bool | str
]:

    serverPID = os.getpid()
    
    response.status_code = status.HTTP_202_ACCEPTED
    
    background_tasks.add_task(
        _terminateCurrentServer,
        serverPID,
    )

    logger.info(
        "Scheduled Galaxy server shutdown for PID %s.",
        serverPID,
    )

    return {
        "success" : True,
        "pid" : serverPID,
        "message" : "Server shutdown requested.",
    }