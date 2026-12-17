import subprocess
import sys

from rich.console import Console

from source.config.RootPaths import BACKEND_PATH
from source.memory.agentMemory import initializeAgentMemory
from source.memory.chatHistoryMemory import initializeChatAgentMemory
from source.terminal.cli.commands.downloadMapLibre import ensureMapLibreAssets
from source.terminal.openTerminal import startNewTerminal
from source.utils.helper import (
    getArguments,
    startServer,
    validateUserEnviromentVariables,
)
from source.utils.logger import logger

serverPID : int
console : Console = Console()


def mainHandler(arguments : dict[str, bool]):

    if arguments["server"] or arguments["agent"]:

        logger.info("Checking MapLibre assets...")

        if not ensureMapLibreAssets():

            logger.warning(
                "MapLibre assets are unavailable. The map window may not load until they can be downloaded."
            )

    logger.info("Initializing Agent Memory...")

    initializeAgentMemory()

    logger.info("Memory Initialized Successfully")

    logger.info("Chat Memory Initializing...")

    initializeChatAgentMemory()

    logger.info("Chat Memory Initlized")

    if arguments["server"]:

        console.print("[bold cyan]•[/bold cyan] Starting background FastAPI server...")

        startServer()

    if arguments["agent"]:

        logger.info("Starting Interactive AI Agent...")

        console.print("[bold green]•[/bold green] Launching Galaxy AI Agent CLI...")

        try:

            startNewTerminal(
                commandArguments = [
                    sys.executable,
                    "main.py"
                ],
                windowTitle = "Galaxy AI - Agent"
            )

        except (RuntimeError, OSError) as terminalError:

            logger.warning(
                f"Could not open separate terminal window ({terminalError}); "
                "starting interactive agent in current terminal."
            )

            subprocess.run(
                args = [sys.executable, "main.py"],
                cwd = BACKEND_PATH,
                check = False
            )


if __name__ == "__main__":

    validateUserEnviromentVariables()

    userArguments : dict[str, bool] = getArguments()

    mainHandler(arguments = userArguments)
