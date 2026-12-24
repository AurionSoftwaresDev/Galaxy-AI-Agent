import os
import platform
import time

from rich.console import Console

import source.agent.runAgent as runAgentState
from source.agent.runAgent import shutdownAgent, startAgent
from source.controllers.keyboardThread.startKeyboardMapping import (
    startKeyboardMappingThread,
)
from source.gui.guiDispatcher import bootstrap_gui, pump_gui_events
from source.memory.agentMemory import initializeAgentMemory
from source.memory.chatHistoryMemory import initializeChatAgentMemory
from source.utils.agentUtils.startupUtils.agentStartupTerminal import (
    galaxyAIAgentStartupTerminal,
)
from source.utils.helper import clearTerminalScreen
from source.utils.logger import logger

console : Console = Console()


def mainAgentHandler() -> None:

    try:

        logger.info("Starting Agent...")

        bootstrap_gui()

        initializeAgentMemory()
        initializeChatAgentMemory()

        clearTerminalScreen(operatingSystem = platform.system())

        galaxyAIAgentStartupTerminal()

        logger.info("Starting Keyboard Mapping Shortcut Thread...")

        startKeyboardMappingThread()

        logger.info("Auto-starting Interactive Chat Mode...")

        startAgent(mode = "chatMode")

    except KeyboardInterrupt:

        console.print("\n[bold yellow]Session interrupted. Goodbye![/bold yellow]")

        shutdownAgent()

        os._exit(0)

    while True:

        try:

            activeThread = runAgentState.currentThread

            pump_gui_events()

            if activeThread is not None and not activeThread.is_alive() and runAgentState.activeMode is None:

                break

            time.sleep(0.02)

        except KeyboardInterrupt:

            console.print("\n[bold red]CTRL + C detected. AI Agent stopped.[/bold red]")

            shutdownAgent()

            os._exit(0)


if __name__ == "__main__":

    logger.info("Agent Application Starting...")

    mainAgentHandler()
