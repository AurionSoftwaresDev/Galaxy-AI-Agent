import time

import requests
from rich import box
from rich.align import Align
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table

from source.config.configs import getServerURL
from source.constants.animation.cli.commands.terminateServerAnimationData import (
    ANIMATION_STEPS_QUEUE,
)
from source.security.localApiAuth import local_api_headers


def terminateServer() -> Table:

    serverTerminationEndpoint : str = "/server/disconnect"

    serverBaseURL : str = getServerURL()

    serverFullTargetURL : str = f"{ serverBaseURL }{ serverTerminationEndpoint }"

    terminalConsole : Console = Console()

    serverStatusGridTable : Table = Table(
        show_header = False,
        padding = (0, 1),
        expand = True
    )

    serverStatusGridTable.add_column(
        header = "Property",
        justify = "left",
        style = "cyan"
    )

    serverStatusGridTable.add_column(
        header = "Status",
        justify = "right"
    )

    terminationStatusPanel = Panel(
        renderable = Align.center(
            renderable = serverStatusGridTable
        ),
        title = "[bold red]⚠️ System Deactivation Sequence[/bold red]",
        border_style = "red",
        box = box.ROUNDED,
        width = 55
    )

    try:

        requests.get(url = serverFullTargetURL, headers = local_api_headers(), timeout = 3.0)

    except requests.ConnectionError:

        terminalConsole.print("")
        terminalConsole.print(
            Align.center(
                Panel(
                    renderable = f"[bold yellow]Server is already offline at[/bold yellow] [dim]{serverBaseURL}[/dim]",
                    title = "[bold yellow]Server Status[/bold yellow]",
                    border_style = "yellow",
                    box = box.ROUNDED,
                    padding = (0, 2)
                )
            )
        )
        terminalConsole.print("")

        return serverStatusGridTable

    terminalConsole.print("")

    with Live(
        renderable = Align.center(
            renderable = terminationStatusPanel
        ),
        console = terminalConsole,
        refresh_per_second = 10
    ) as liveRenderer:

        for systemPropertyLabel, executionStatusText in ANIMATION_STEPS_QUEUE:

            time.sleep(0.3)

            serverStatusGridTable.add_row(systemPropertyLabel, executionStatusText)

            liveRenderer.update(Align.center(terminationStatusPanel))

    terminalConsole.print("")

    return serverStatusGridTable
