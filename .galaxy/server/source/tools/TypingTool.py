import json
import time

from langchain_core.tools import tool

from source.models.toolModels.TypingModel import TypingModel
from source.security.permissionManager import PermissionManager
from source.utils.logger import logger

# Try to import PyAutoGUI for OS-level GUI control
try:

    import pyautogui

    HAS_PYAUTOGUI = True

except Exception:
    
    # GUI backends may fail to import when there is no interactive display.

    HAS_PYAUTOGUI = False

# Try to import Keyboard as a fallback mechanism
try:

    import keyboard

    HAS_KEYBOARD = True

except Exception:

    HAS_KEYBOARD = False


@tool(
    args_schema = TypingModel,
    description = """
        Useful for typing text into the user's computer keyboard or active window.
        
        Use this tool when the user explicitly requests to type, enter, write, or input 
        text into the currently active text box, application, or command line interface.
        
        Input: Accepts the exact string under the 'text' key.
        
        Behavior: The tool automatically handles a 3-second delay internally to let the 
        user click on the target input field before it starts typing. It types the text 
        exactly as provided with a slight character delay and presses 'Enter' at the end.
        
        Rules: Never modify, summarize, translate, or rewrite the text string unless 
        specifically instructed by the user. Pass the text exactly as requested.
    """,
    name_or_callable = "typing_text",
)
def typingTool(
    text : str,
    wait_time : float = 3.0,
) -> str:

    delay : float = 0.05

    logger.info(
        "AI Agent Called typing_text Tool...",
    )

    permission = PermissionManager(
        data = {
            "tool_name" : "typing_text",
            "title" : "Galaxy AI wants to type into the active application",
            "details" : f"Exact text ({len(text)} characters):\n{text}\n\nInitial wait: {wait_time} seconds.",
        },
    ).askPermission()
    
    if not permission is True:
        
        return json.dumps(
            permission,
            indent = 2,
        )

    if len(
        text,
    ) > 10_000:
        
        return json.dumps(
            {
                "Status" : "Failed",
                "Reason" : "Typing request exceeds 10,000 characters.",
            },
        )

    # Internal delay to allow user to focus on the target window
    time.sleep(
        max(
            0.0,
            min(
                wait_time,
                15.0,
            ),
        ),
    )

    # Strategy 1: Attempt using PyAutoGUI
    if HAS_PYAUTOGUI:

        try:

            pyautogui.write(
                text,
                interval = delay,
            )

            pyautogui.press(
                "enter",
            )

            logger.info(
                "AI Agent Typed Successfully using PyAutoGUI!",
            )

            return json.dumps(
                obj = [
                    {
                        "Status" : "Typed",
                        "Given Typing Text" : text,
                    },
                ],
                indent = 4,
            )

        except Exception as e:

            logger.error(
                f"AI Agent Failed To Type. PyAutoGUI failed: {e}. Trying fallback...",
            )

    # Strategy 2: Fallback to Keyboard Module
    if HAS_KEYBOARD:

        try:

            keyboard.write(
                text,
                delay = delay,
            )

            keyboard.press(
                "enter",
            )

            logger.info(
                "AI Agent Typed Successfully using Keyboard module!",
            )

            return json.dumps(
                obj = [
                    {
                        "Status" : "Typed",
                        "Given Typing Text" : text,
                    },
                ],
                indent = 4,
            )

        except Exception as exception:

            logger.critical(
                f"AI Agent Failed To Type. Keyboard Fallback Also Failed : {exception}",
            )
    
    else:

        logger.critical(
            "Both PyAutoGUI and Keyboard modules are unavailable or failed.",
        )

    # Return failure response if both methods fail
    return json.dumps(
        [
            {
                "Status" : "Failed",
                "Given Typing Text" : text,
            },
        ],
        indent = 4,
    )
