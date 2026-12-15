import os

from rich import box
from rich.console import Console
from rich.panel import Panel


def exit() -> None:

    from source.agent.runAgent import shutdownAgent

    console : Console = Console()

    shutdownAgent()

    console.print("")
    console.print(
        Panel(
            renderable = "[bold red]Galaxy AI Agent session closed. Goodbye![/bold red]",
            border_style = "red",
            box = box.ROUNDED,
            padding = (0, 2),
            expand = False
        )
    )

    os._exit(0)