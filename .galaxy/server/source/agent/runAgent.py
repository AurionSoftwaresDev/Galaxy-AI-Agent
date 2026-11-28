import asyncio
import threading
from typing import Literal

from rich.console import Console

from source.chat.agentChat import chat
from source.constants.styles.richFontColors import RICH_COLORS
from source.utils.agentUtils.startupUtils.typingAnimation import typingTextOnTerminal
from source.utils.logger import logger

ModeType = Literal["chatMode", "speakMode"]

# Global Threads States
currentThread   :     threading.Thread | None                = None
currentLoop     :     asyncio.AbstractEventLoop | None       = None
currentTask     :     asyncio.Task | None                    = None
activeMode      :     ModeType | None                        = None
isAppClosing    :     bool                                      = False


async def main(mode : ModeType) -> None:

    global          currentTask

    console       : Console  =   Console()
    agent_running : bool     =   True

    try:

        if mode == "chatMode":

            logger.info("User Choose Chat Message Mode!")

            with console.capture() as capture:

                console.print(
                    f"[{RICH_COLORS['bright'][2] }][Success][/{RICH_COLORS['bright'][2]}]"
                )

            successMessage = capture.get().replace("\n", "")
            
            typingTextOnTerminal(text = f"{ successMessage } You Are Switch To Chat Mode!\n", speed = 0.03)

            while agent_running:

                currentTask = asyncio.create_task(
                    coro = chat()
                )
                agent_running = await currentTask

        elif mode == "speakMode":

            logger.info("User Choose Speak Mode!")

            with console.capture() as capture:

                console.print(
                    f"[{RICH_COLORS['bright'][3]}][Unregistered Request][/{RICH_COLORS['bright'][3]}]"
                )

            warningMessage = capture.get().replace("\n", "")

            typingTextOnTerminal(text = f"\n{ warningMessage } This Is Not Implement!\n")

    except asyncio.CancelledError:

        logger.info(f"Old thread task cancelled for heavy refresh ({ mode }).")

    finally:

        currentTask = None


def _threadWorker(mode : ModeType) -> None:

    global currentLoop

    currentLoop = asyncio.new_event_loop()

    asyncio.set_event_loop(loop = currentLoop)

    try:

        currentLoop.run_until_complete(
            future = main(
                mode = mode
            )
        )

    finally:

        currentLoop.close()

        currentLoop = None

        if not isAppClosing and activeMode is not None:

            logger.info(f"Old thread terminated. Starting fresh { activeMode } thread...")

            startAgent(mode = activeMode)


def startAgent(mode : ModeType) -> bool:

    global currentThread, activeMode, isAppClosing

    isAppClosing = False
    activeMode   = mode

    try:

        threadName = "AgentChatModeThread" if mode == "chatMode" else "AgentSpeakModeThread"

        currentThread = threading.Thread(
            target = _threadWorker,
            args = (
                mode,
            ),
            name = threadName,
            daemon = True,
        )

        currentThread.start()

        return True

    except threading.ThreadError as exception:

        print("[!] Thread Error Exception:", exception)

        return False

def refreshAgentThread() -> None:

    global currentLoop, currentTask

    print("\n[*] Heavy Refresh: Killing old thread & spawning new one...")

    if currentLoop and currentTask and not currentTask.done():

        currentLoop.call_soon_threadsafe(callback = currentTask.cancel)

def shutdownAgent() -> None:
    
    global isAppClosing, currentLoop, currentTask

    isAppClosing = True

    print("\n[+] Agent Shutdown...")

    logger.info("User Shutdown The AI Agent")

    if currentLoop and currentTask and not currentTask.done():

        currentLoop.call_soon_threadsafe(currentTask.cancel)
