import json

from langchain_core.tools import StructuredTool
from pydantic import ValidationError

from source.models.toolModels.desktopControlModels import (
    DesktopClickModel,
    DesktopHotkeyModel,
    DesktopScrollModel,
)
from source.security.permissionManager import PermissionManager
from source.utils.logger import logger

try:
    
    import pyautogui

except Exception:
    # GUI backends may fail to import when there is no interactive display.
    
    pyautogui = None


def _approved(
    tool_name : str,
    details : str,
) -> bool:
    
    result = PermissionManager(
        data = {
            "tool_name" : tool_name,
            "title" : "Galaxy AI wants to control the desktop",
            "details" : details,
        },
    ).askPermission()
    
    return result is True


def desktopClick(
    x : int,
    y : int,
    button : str = "left",
    clicks : int = 1,
) -> str:
    
    """Click a visible screen coordinate after the user approves the exact action."""
    
    if pyautogui is None:
        
        return json.dumps(
            {
                "status" : "unavailable",
                "reason" : "PyAutoGUI is not installed.",
            },
        )
    
    try:
        
        request = DesktopClickModel(
            x = x,
            y = y,
            button = button,
            clicks = clicks,
        )
        
        width, height = pyautogui.size()
        
        if request.x >= width or request.y >= height:
            
            return json.dumps(
                {
                    "status" : "failed",
                "reason" : f"Coordinates must be within the primary monitor ({width}x{height}). Secondary-monitor coordinates are unsupported.",
                },
            )
        
        details = f"Click {request.button} at ({request.x}, {request.y}); count: {request.clicks}."
        
        if not _approved(
            "desktop_click",
            details,
        ):
            
            return json.dumps(
                {
                    "status" : "denied",
                },
            )
        
        pyautogui.click(
            x = request.x,
            y = request.y,
            button = request.button,
            clicks = request.clicks,
            interval = 0.12,
        )
        
        return json.dumps(
            {
                "status" : "clicked",
                "x" : request.x,
                "y" : request.y,
                "button" : request.button,
                "clicks" : request.clicks,
            },
        )
    
    except ValidationError as error:
        
        return json.dumps(
            {
                "status" : "failed",
                "reason" : str(
                    error,
                ),
            },
        )
    
    except Exception as error:
        
        logger.warning(
            "Desktop click failed: %s",
            error,
        )
        
        return json.dumps(
            {
                "status" : "failed",
                "reason" : "Desktop click failed; check that an interactive desktop is available.",
            },
        )


def desktopScroll(
    amount : int,
) -> str:
    
    """Scroll the active desktop view by a bounded number of units."""
    
    if pyautogui is None:
        
        return json.dumps(
            {
                "status" : "unavailable",
                "reason" : "PyAutoGUI is not installed.",
            },
        )
    
    try:
        
        amount = int(
            amount,
        )
        
        if amount == 0 or abs(
            amount,
        ) > 10:
            
            return json.dumps(
                {
                    "status" : "failed",
                    "reason" : "Scroll amount must be between -10 and 10 and cannot be zero.",
                },
            )
        
        if not _approved(
            "desktop_scroll",
            f"Scroll the active view by {amount} units (positive is up).",
        ):
            
            return json.dumps(
                {
                    "status" : "denied",
                },
            )
        
        pyautogui.scroll(
            amount,
        )
        
        return json.dumps(
            {
                "status" : "scrolled",
                "amount" : amount,
            },
        )
    
    except Exception as error:
        
        logger.warning(
            "Desktop scroll failed: %s",
            error,
        )
        
        return json.dumps(
            {
                "status" : "failed",
                "reason" : "Desktop scroll failed; check that an interactive desktop is available.",
            },
        )


def desktopHotkey(
    keys : list[str],
) -> str:
    
    """Press a short key combination after approval; individual text entry uses typing_text."""
    
    if pyautogui is None:
        
        return json.dumps(
            {
                "status" : "unavailable",
                "reason" : "PyAutoGUI is not installed.",
            },
        )
    
    try:
        
        request = DesktopHotkeyModel(
            keys = keys,
        )
        
        allowed = {
            "ctrl",
            "alt",
            "shift",
            "win",
            "command",
            "option",
            "enter",
            "esc",
            "tab",
            "space",
            "backspace",
            "delete",
            "up",
            "down",
            "left",
            "right",
            "home",
            "end",
            "pageup",
            "pagedown",
            "c",
            "v",
            "x",
            "z",
            "y",
            "a",
            "s",
            "f",
            "w",
            "t",
            "r",
            "p",
            "l",
            "n",
            "o",
            "d",
            "1",
            "2",
            "3",
            "4",
            "5",
            "6",
            "7",
            "8",
            "9",
            "0",
        }
        
        normalized = [key.strip().lower() for key in request.keys]
        
        if any(key not in allowed for key in normalized) or len(
            set(
                normalized,
            ),
        ) != len(
            normalized,
        ):
            
            return json.dumps(
                {
                    "status" : "failed",
                    "reason" : "Use a supported, non-repeated shortcut key combination.",
                },
            )
        
        details = "Press shortcut: " + "+".join(
            normalized,
        ) + "."
        
        if not _approved(
            "desktop_hotkey",
            details,
        ):
            
            return json.dumps(
                {
                    "status" : "denied",
                },
            )
        
        pyautogui.hotkey(
            *normalized,
        )
        
        return json.dumps(
            {
                "status" : "pressed",
                "keys" : normalized,
            },
        )
    
    except ValidationError as error:
        
        return json.dumps(
            {
                "status" : "failed",
                "reason" : str(
                    error,
                ),
            },
        )
    
    except Exception as error:
        
        logger.warning(
            "Desktop shortcut failed: %s",
            error,
        )
        
        return json.dumps(
            {
                "status" : "failed",
                "reason" : "Desktop shortcut failed; check that an interactive desktop is available.",
            },
        )


desktopClickTool = StructuredTool.from_function(
    func = desktopClick,
    args_schema = DesktopClickModel,
    name = "desktop_click",
    description = "Click a coordinate on the primary monitor (one click or double-click) after approval. Secondary-monitor coordinates are unsupported. Use only when explicitly requested.",
)
desktopScrollTool = StructuredTool.from_function(
    func = desktopScroll,
    args_schema = DesktopScrollModel,
    name = "desktop_scroll",
    description = "Scroll the active desktop view by -10 to 10 units after approval. Positive is up. Use only on explicit user request.",
)
desktopHotkeyTool = StructuredTool.from_function(
    func = desktopHotkey,
    args_schema = DesktopHotkeyModel,
    name = "desktop_hotkey",
    description = "Press a supported keyboard shortcut of 2 to 4 keys after approval. Use typing_text for typing text; use this only for an explicitly requested shortcut.",
)
