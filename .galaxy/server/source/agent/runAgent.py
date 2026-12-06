import asyncio
import threading
from typing import Literal

from rich.console import Console

from source.chat.agentChat import chat
from source.utils.logger import logger

ModeType = Literal["chatMode", "speakMode"]

# Global Threads States
currentThread   :     threading.Thread | None                = None
currentLoop     :     asyncio.AbstractEventLoop | None       = None
currentTask     :     asyncio.Task | None                    = None
activeMode      :     ModeType | None                        = None
isAppClosing    :     bool                                   = False


async def main(mode : ModeType) -> None:

    global          currentTask, activeMode

    console       : Console  =   Console()
    agent_running : bool     =   True

    try:

        if mode == "chatMode":

            logger.info("User Choose Chat Message Mode!")

            console.print(
                "[bold green]● Interactive Chat Mode Ready[/bold green] "
                "[dim]— Type your prompt or /help for commands[/dim]\n"
            )

            while agent_running and activeMode == "chatMode":

                currentTask = asyncio.create_task(
                    coro = chat()
                )
                agent_running = await currentTask

        elif mode == "speakMode":

            logger.info("User Choose Speak Mode!")

            from source.speech.speechSession import runSpeechMode

            currentTask = asyncio.create_task(
                coro = runSpeechMode()
            )

            await currentTask

            # Speech mode finished (user chose "back to chat" or it is unavailable):
            # hand the terminal back to the normal chat loop.
            if not isAppClosing and activeMode == "speakMode":

                activeMode = "chatMode"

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

        # Only hand over when the mode CHANGED (chat <-> speech). A normal end of the
        # same mode (e.g. the user typed exit) keeps its previous behaviour.
        if not isAppClosing and activeMode is not None and activeMode != mode:

            logger.info(f"Old thread terminated. Starting fresh { activeMode } thread...")

            _spawnAgentThread(mode = activeMode)


def _spawnAgentThread(mode : ModeType) -> bool:

    global currentThread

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


def startAgent(mode : ModeType) -> bool:

    global activeMode, isAppClosing

    if currentThread is not None and currentThread.is_alive() and activeMode == mode:

        return True

    isAppClosing    =   False
    activeMode      =   mode

    # A different mode is still running (e.g. chat prompt open while the speech
    # shortcut is pressed): cancel it. Its worker thread then starts a fresh thread
    # for the new activeMode, so two modes never fight over the terminal.
    if (
        currentThread is not None
        and currentThread.is_alive()
        and currentLoop is not None
    ):

        if currentTask is not None and not currentTask.done():

            currentLoop.call_soon_threadsafe(callback = currentTask.cancel)

        return True

    return _spawnAgentThread(mode = mode)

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
