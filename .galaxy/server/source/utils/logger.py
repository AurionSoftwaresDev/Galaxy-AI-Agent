import logging
import shutil
import threading
from pathlib import Path

from source.config.LogPaths import AGENT_LOGS_PATH, SERVER_LOGS_PATH
from source.utils.getCurrentDateTime import getCurrentDate

logger : logging.Logger = logging.getLogger(name = "Galaxy")

logger.setLevel(level = logging.DEBUG)
logger.propagate = False

server_logger : logging.Logger = logging.getLogger(name = "Galaxy Server")

server_logger.setLevel(level = logging.DEBUG)
server_logger.propagate = False

LOG_LOCK = threading.RLock()

LOG_FORMATTER : logging.Formatter = logging.Formatter(
    fmt = (
        "\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "[%(asctime)s] [%(levelname)s] %(name)s\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "  Module   : %(filename)s\n"
        "  Function : %(funcName)s()\n"
        "  Line     : %(lineno)d\n"
        "  Message  : %(message)s\n"
    ),
    datefmt = "%d-%m-%Y %H:%M:%S",
)


def configureLogger() -> None:
    
    """Configure the Galaxy AI Agent logger."""

    with LOG_LOCK:

        AGENT_LOGS_PATH.mkdir(parents = True, exist_ok = True)

        logsFile = AGENT_LOGS_PATH / f"agent_{getCurrentDate()}.log"

        for handler in logger.handlers[:]:

            if isinstance(handler, logging.FileHandler):

                if Path(handler.baseFilename) == logsFile.resolve():

                    return

                logger.removeHandler(hdlr = handler)

                handler.close()

        file_handler = logging.FileHandler(
            filename = logsFile,
            mode = "a",
            encoding = "utf-8",
        )

        file_handler.setLevel(level = logging.DEBUG)

        file_handler.setFormatter(fmt = LOG_FORMATTER)

        logger.addHandler(hdlr = file_handler)


def cleanUpAgentLogs() -> None:
    
    """Clean up agent log files and reconfigure the logger."""

    with LOG_LOCK:

        try:

            for handler in logger.handlers[:]:

                if isinstance(handler, logging.FileHandler):

                    logger.removeHandler(hdlr = handler)

                    handler.flush()

                    handler.close()

            if AGENT_LOGS_PATH.exists():

                shutil.rmtree(AGENT_LOGS_PATH)

            AGENT_LOGS_PATH.mkdir(parents = True, exist_ok = True)

        finally:

            configureLogger()


def configureServerLogger() -> None:
    
    """Configure the Galaxy Server logger."""

    with LOG_LOCK:

        SERVER_LOGS_PATH.mkdir(parents = True, exist_ok = True)

        logsFile = SERVER_LOGS_PATH / f"server_{getCurrentDate()}.log"

        for handler in server_logger.handlers[:]:

            if isinstance(handler, logging.FileHandler):

                if Path(handler.baseFilename) == logsFile.resolve():

                    return

                server_logger.removeHandler(hdlr = handler)

                handler.close()

        file_handler = logging.FileHandler(
            filename = logsFile,
            mode = "a",
            encoding = "utf-8",
        )

        file_handler.setLevel(level = logging.DEBUG)

        file_handler.setFormatter(fmt = LOG_FORMATTER)

        server_logger.addHandler(hdlr = file_handler)


configureLogger()
configureServerLogger()
