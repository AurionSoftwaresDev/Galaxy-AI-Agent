import platform
import threading

import keyboard

from source.constants.keyboardShortcuts import agentShortCuts, clearScreenShortCut
from source.utils.agentUtils.core.handleAgentShortcuts import handleAgentShortcuts
from source.utils.helper import clearTerminalScreen
from source.utils.logger import logger


def handleAllShortcutsAndKeyBinds():

    stopSignal : threading.Event = threading.Event()

    currentOperatingSystem : str = platform.system()

    try:

        keyboard.add_hotkey(
            hotkey = clearScreenShortCut,
            callback = clearTerminalScreen,
            args = (currentOperatingSystem,)
        )

        for agentShortcut in agentShortCuts:

            keyboard.add_hotkey(
                hotkey = agentShortcut,
                callback = handleAgentShortcuts,
                args = (agentShortcut,)
            )

    except Exception as exception:

        logger.warning(
            f"Global keyboard shortcuts disabled in this environment: { exception }"
        )

        return

    while not stopSignal.is_set():

        try:

            keyboard.wait()

        except (
            KeyboardInterrupt,
            OSError,
            AttributeError,
            ImportError,
        ) as exception:

            logger.warning(
                f"Global keyboard listener stopped: { exception }"
            )

            stopSignal.set()