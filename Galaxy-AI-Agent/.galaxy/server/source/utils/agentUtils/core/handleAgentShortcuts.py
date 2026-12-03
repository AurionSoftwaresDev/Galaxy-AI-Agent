import os
import time

from source.agent.runAgent import startAgent
from source.constants.keyboardShortcuts import KEY_MODIFIER
from source.utils.agentUtils.startupUtils.typingAnimation import typingTextOnTerminal
from source.utils.logger import logger
from source.utils.Terminal.TerminalContextShared import terminalUI


def handleAgentShortcuts(shortcut):

    if shortcut == f"{KEY_MODIFIER}+alt+q":

        logger.info(f"User Pressed {KEY_MODIFIER}+ALT+Q For Exit")
        logger.info("AI Agent Stopping...")

        typingTextOnTerminal(text = f"[SUCCESS] You Are Pressed {KEY_MODIFIER}+ALT+Q For Stop AI Agent")

        os._exit(0)

    if shortcut == f"{KEY_MODIFIER}+shift+c": 

        terminalUI.loading(loading_message = "Agent Shoutdowing....")

        time.sleep(2)

        os._exit(0)

    if shortcut == f"{KEY_MODIFIER}+alt+shift+c": startAgent(mode = "chatMode")

    if shortcut == f"{KEY_MODIFIER}+alt+r": startAgent(mode = "speakMode")
    

        