import subprocess
import sys

if getattr(sys, "frozen", False) and any(
    argument in {"-h", "--help"} for argument in sys.argv[1:]
):
    print("Galaxy Runtime\nUsage: Galaxy Runtime [server=true] [agent=true]")
    raise SystemExit(0)

from rich.console import Console

from source.config.RootPaths import BACKEND_PATH
from source.memory.agentMemory import initializeAgentMemory
from source.memory.chatHistoryMemory import initializeChatAgentMemory
from source.terminal.cli.commands.downloadMapLibre import ensureMapLibreAssets
from source.terminal.openTerminal import startNewTerminal
from source.utils.helper import (
    getArguments,
    getExecutableExtension,
    startServer,
)
from source.utils.logger import logger

serverPID   : int 
console     : Console = Console()


def mainHandler(arguments : dict[str, bool]):

    if arguments["server"] or arguments["agent"]:

        logger.info("Checking MapLibre assets...")

        if not ensureMapLibreAssets():

            logger.warning(
                "MapLibre assets are unavailable. The map window may not load until they can be downloaded."
            )

    # The interactive agent runs in its own process and initializes both stores
    # in mainAgentHandler(). Initialize them here only for server-only startup,
    # otherwise the launcher and CLI child emit duplicate startup logs and
    # validate the same databases twice.
    if not arguments["agent"]:

        logger.info("Initializing Agent Memory...")

        initializeAgentMemory()

        logger.info("Memory Initialized Successfully")

        logger.info("Chat Memory Initializing...")

        initializeChatAgentMemory()

        logger.info("Chat Memory Initialized")

    if arguments["server"]:

        console.print("[bold cyan]•[/bold cyan] Starting background FastAPI server...")

        try:
            startServer()
        except (FileNotFoundError, RuntimeError, OSError) as error:
            console.print(f"[bold red]Server startup failed:[/bold red] {error}")
            logger.exception("Galaxy Runtime could not start the server")
            raise SystemExit(1) from error

    if arguments["agent"]:

        logger.info("Starting Interactive AI Agent...")

        console.print("[bold green]•[/bold green] Launching Galaxy CLI...")

        cliCommand = [
            (
                str(getExecutableExtension("Galaxy CLI"))
                if getattr(sys, "frozen", False)
                else sys.executable
            ),
            *([] if getattr(sys, "frozen", False) else ["main.py"]),
        ]

        try:

            startNewTerminal(
                commandArguments = cliCommand,
                windowTitle = "Galaxy CLI"
            )

        except (RuntimeError, OSError) as terminalError:

            logger.warning(
                f"Could not open separate terminal window ({terminalError}); "
                "starting interactive agent in current terminal."
            )

            subprocess.run(
                args = cliCommand,
                cwd = BACKEND_PATH,
                check = False
            )


if __name__ == "__main__":

    userArguments : dict[str, bool] = getArguments()

    mainHandler(arguments = userArguments)
