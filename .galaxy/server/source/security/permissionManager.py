import sys

import questionary
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from source.security.permissionBridge import request_ui_permission
from source.utils.logger import logger


class PermissionManager:

    def __init__(
            self, data : dict[str, str],
            beforePrompt = None,
            afterPrompt = None
        ):

        self.userChoiceOptions : list = [
            "Allow",
            "Deny"
        ]

        self.beforePrompt       =   beforePrompt
        self.afterPrompt        =   afterPrompt

        self.ToolName : str     =   data["tool_name"]
        self.title : str        =   data["title"]
        self.details : str      =   data["details"]

        self.content : Text     =   Text()

        self.console : Console  =   Console()

        self.content.append(text = f"AI Agent Permission Required For \"{ self.ToolName }\" Tool\n", style = "bold")
        self.content.append(text = f"{self.title}\n")
        self.content.append(text = f"{self.details}\n\n",style = "dim")

    def askPermission(self) -> bool | dict[str, str | bool]:

        ui_decision = request_ui_permission({
            "tool_name": self.ToolName,
            "title": self.title,
            "details": self.details,
        })
        if ui_decision is not None:
            return True if ui_decision else self._denied()
        if sys.stdin is None or not sys.stdin.isatty():
            logger.warning("No permission UI is available; denying protected tool execution.")
            return self._denied()

        if self.beforePrompt:

            self.beforePrompt()

        logger.info(f"AI Agent Ask Permission For \"{ self.ToolName }\" Tool Execution")

        try:

            self.console.print(
                Panel(
                    renderable = self.content,
                    border_style = "cyan",
                    padding = (1, 2),
                    expand = False
                )
            )

            userPermission = questionary.select(
                "Allow This Operation?",
                choices = self.userChoiceOptions,
                pointer = ">"
            ).ask()

            if isinstance(userPermission, str) and userPermission.lower() == "allow":

                logger.info(f"""User \"Allowed\" To Execute \"{ self.ToolName }\" Tool
                                            ^^^^^^^^^
                    """
                )

                return True

            logger.info(f"""User \"Deny\" To Execute \"{ self.ToolName }\" Tool
                                            ^^^^^^
                """
            )

            return self._denied()

        finally:

            if self.afterPrompt:
                self.afterPrompt()

    def _denied(self) -> dict[str, str | bool]:
        return {
            "Success": False,
            "Status": "Permission Denied!",
            "Tool Name": self.ToolName,
            "Information": f"User Denied For This {self.ToolName} Tool Operation",
        }
