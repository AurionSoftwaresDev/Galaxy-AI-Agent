import logging
import shutil
import time

import requests

from source.security.localApiAuth import local_api_headers
from rich.align import Align
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.progress_bar import ProgressBar
from rich.table import Table

from source.config.configs import getServerURL
from source.config.LogPaths import AGENT_LOGS_PATH, SERVER_LOGS_PATH
from source.constants.animation.cli.commands.cleanupLogsAnimationData import (
    CLEAN_UP_ANIMATION_QUEUE,
)
from source.utils.helper import startServer
from source.utils.logger import (
    LOG_LOCK,
    configureLogger,
    configureServerLogger,
    logger,
    server_logger,
)


def _closeFileHandlers(targetLogger : logging.Logger) -> None:

    for handler in targetLogger.handlers[:]:

        if isinstance(handler, logging.FileHandler):

            targetLogger.removeHandler(hdlr = handler)

            handler.flush()

            handler.close()


def _safeRemoveLogDir(path) -> None:

    lastError = None

    for _ in range(5):

        try:

            if path.exists():

                shutil.rmtree(path)

            return

        except PermissionError as error:

            lastError = error

            time.sleep(0.3)

    if lastError is not None:

        raise lastError


def cleanUpLogs() -> None:

    serverBaseURL : str = getServerURL()

    wasServerRunning : bool = False

    try:

        healthCheck = requests.get(url = f"{ serverBaseURL }/health", headers = local_api_headers(), timeout = 1.5)

        wasServerRunning = healthCheck.status_code == 200

    except requests.RequestException:

        wasServerRunning = False

    if wasServerRunning:

        try:

            requests.get(url = f"{ serverBaseURL }/server/disconnect", headers = local_api_headers(), timeout = 3.0)

        except requests.RequestException:

            pass

    with LOG_LOCK:

        try:

            _closeFileHandlers(logger)
            _closeFileHandlers(server_logger)

            _safeRemoveLogDir(SERVER_LOGS_PATH)
            _safeRemoveLogDir(AGENT_LOGS_PATH)

            SERVER_LOGS_PATH.mkdir(parents = True, exist_ok = True)
            AGENT_LOGS_PATH.mkdir(parents = True, exist_ok = True)

        finally:

            configureLogger()
            configureServerLogger()

    logger.info("Agent and server logs cleanup completed.")

    terminalConsole : Console = Console()

    logsWipeGridTable : Table = Table(
        show_header = False,
        padding = (0, 1),
        expand = True
    )

    totalAnimationFrames : int = len(CLEAN_UP_ANIMATION_QUEUE)

    progressIncrementSteps : float = 100 / totalAnimationFrames

    currentProgressTrackerPercentage : float = 0.0

    currentActiveProgressBar : ProgressBar = ProgressBar(
        total = 100,
        completed = int(currentProgressTrackerPercentage),
        width = 45
    )

    uiElementsGroupContainer : Group = Group(
        Align.center(
            renderable = currentActiveProgressBar
        ),
        "",
        logsWipeGridTable
    )

    logsCleaningStatusPanel = Panel(
        renderable = Align.center(renderable = uiElementsGroupContainer),
        title = "[bold magenta]🧹 System Logs Maintenance (CLI)[/bold magenta]",
        border_style = "magenta",
        width = 58
    )

    logsWipeGridTable.add_column(
        header = "Operation Phase",
        justify = "left",
        style = "cyan"
    )

    logsWipeGridTable.add_column(
        header = "Execution State",
        justify = "right"
    )

    terminalConsole.print("")

    with Live(
        renderable = Align.center(renderable = logsCleaningStatusPanel),
        console = terminalConsole,
        refresh_per_second = 10
    ) as dashboardLiveRenderer:

        for maintenanceStepLabel, operationStatusText in CLEAN_UP_ANIMATION_QUEUE:

            time.sleep(0.3)

            currentProgressTrackerPercentage += progressIncrementSteps

            logsWipeGridTable.add_row(maintenanceStepLabel, operationStatusText)

            updatedProgressBar = ProgressBar(
                total = 100,
                completed = int(currentProgressTrackerPercentage),
                width = 45
            )

            uiElementsGroupContainer.renderables[0] = Align.center(
                renderable = updatedProgressBar
            )

            dashboardLiveRenderer.update(
                renderable = Align.center(
                    renderable = logsCleaningStatusPanel
                )
            )

    if wasServerRunning:

        startServer()

    terminalConsole.print("")
