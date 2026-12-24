import time

import requests
from rich import box
from rich.align import Align
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table

from source.config.configs import getServerURL
from source.constants.animation.cli.commands.startServerAnimationData import (
    ANIMATION_STEPS_QUEUE,
)
from source.security.localApiAuth import local_api_headers
from source.utils.helper import startServer


def startAgentServer() -> Table:

    terminalConsole: Console = Console()
    serverURL : str = getServerURL()

    serverActivationGridTable : Table = Table(
        show_header = False,
        padding = (0, 1),
        expand = True
    )

    serverActivationGridTable.add_column(
        header = "Initialization Step",
        justify = "left",
        style = "cyan"
    )

    serverActivationGridTable.add_column(
        header = "Status Metric",
        justify = "right"
    )

    try:

        healthResponse = requests.get(url = f"{ serverURL }/health", headers = local_api_headers(), timeout = 1.5)

        if healthResponse.status_code == 200:

            terminalConsole.print("")
            terminalConsole.print(
                Align.center(
                    Panel(
                        renderable = f"[bold cyan]Server is already running at[/bold cyan] [bold green]{serverURL}[/bold green]",
                        title = "[bold cyan]Server Status[/bold cyan]",
                        border_style = "cyan",
                        box = box.ROUNDED,
                        padding = (0, 2)
                    )
                )
            )
            terminalConsole.print("")

            return serverActivationGridTable

    except requests.RequestException:

        pass

    activationStatusPanel = Panel(
        renderable = Align.center(
            renderable = serverActivationGridTable
        ),
        title = "[bold green]🚀 System Activation Sequence[/bold green]",
        border_style = "green",
        box = box.ROUNDED,
        width = 55
    )

    try:
        startServer()
    except (FileNotFoundError, RuntimeError, OSError) as error:
        terminalConsole.print(
            Align.center(
                Panel(
                    f"[bold red]Could not start Galaxy Server[/bold red]\n[white]{error}[/white]",
                    title="[bold red]Server Startup Failed[/bold red]",
                    border_style="red",
                    box=box.ROUNDED,
                    padding=(1, 2),
                )
            )
        )
        return serverActivationGridTable

    terminalConsole.print("")

    with Live(
        renderable = Align.center(
            renderable = activationStatusPanel
        ),
        console = terminalConsole,
        refresh_per_second = 10
    ) as liveRenderer:

        for systemInitializationLabel, operationStatusText in ANIMATION_STEPS_QUEUE:

            time.sleep(0.3)

            serverActivationGridTable.add_row(systemInitializationLabel, operationStatusText)

            liveRenderer.update(
                renderable = Align.center(
                    renderable = activationStatusPanel
                )
            )

    terminalConsole.print("")

    return serverActivationGridTable
