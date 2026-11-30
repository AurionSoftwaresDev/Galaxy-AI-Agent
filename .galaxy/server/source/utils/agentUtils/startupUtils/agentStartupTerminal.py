import platform

import pyfiglet
from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from source.agent.agent import getCurrentProviderAndModel
from source.agent.agentTools import AGENT_TOOLS
from source.constants.agentInformations import agentName, agentVersion
from source.constants.keyboardShortcuts import KEY_MODIFIER
from source.utils.helper import clearTerminalScreen


def galaxyAIAgentStartupTerminal(font: str = "slant", style: str = "bold bright_cyan", speed : float = 0.002):

    clearTerminalScreen(platform.system())

    console = Console()

    agentNameInASCIIArt = pyfiglet.figlet_format(agentName, font = font).rstrip()

    activeProvider, _, activeModel = getCurrentProviderAndModel()

    bannerText = Text(agentNameInASCIIArt, style = style)

    subtitleText = Text()
    subtitleText.append(f" {agentName} ", style = "bold white on cyan")
    subtitleText.append(f" {agentVersion} ", style = "bold black on bright_green")
    subtitleText.append("  •  Interactive Terminal CLI & Agent Runtime", style = "dim white")

    statusTable = Table.grid(padding = (0, 2), expand = True)
    statusTable.add_column(justify = "left", style = "bold cyan", ratio = 1)
    statusTable.add_column(justify = "left", style = "white", ratio = 2)

    statusTable.add_row("Active Provider", f"[magenta]{activeProvider}[/magenta]")
    statusTable.add_row("Active Model", f"[green]{activeModel}[/green]")
    statusTable.add_row("Loaded Tools", f"[yellow]{len(AGENT_TOOLS)} registered[/yellow]")
    statusTable.add_row("Environment", f"[dim]{platform.system()} • Python {platform.python_version()}[/dim]")

    quickCommandsTable = Table(
        show_header = True,
        header_style = "bold magenta",
        box = box.SIMPLE,
        expand = True,
        padding = (0, 1)
    )
    quickCommandsTable.add_column("Quick Command", style = "bold green", no_wrap = True)
    quickCommandsTable.add_column("Action", style = "white")
    quickCommandsTable.add_column("Shortcut", style = "bold bright_cyan", no_wrap = True)

    mod = KEY_MODIFIER.upper()
    quickCommandsTable.add_row("/help", "View all commands & help menu", f"{mod}+ALT+SHIFT+C (Chat)")
    quickCommandsTable.add_row("/change-model", "Switch provider or model", f"{mod}+ALT+R (Voice)")
    quickCommandsTable.add_row("/status", "Check API server & engine health", f"{mod}+SHIFT+L (Clear)")
    quickCommandsTable.add_row("/version", "Inspect version & runtime info", f"{mod}+ALT+Q (Quit)")

    dashboardGroup = Group(
        Align.center(bannerText),
        "",
        Align.center(subtitleText),
        "",
        Panel(
            renderable = statusTable,
            title = "[bold cyan]Runtime Overview[/bold cyan]",
            border_style = "cyan",
            box = box.ROUNDED,
            padding = (0, 2)
        ),
        Panel(
            renderable = quickCommandsTable,
            title = "[bold magenta]Quick Start & Shortcuts[/bold magenta]",
            border_style = "magenta",
            box = box.ROUNDED,
            padding = (0, 1)
        ),
        Align.center(
            Text(
                "Tip: Type your message directly below, or start with / for CLI commands.",
                style = "italic dim cyan"
            )
        )
    )

    console.print("")
    console.print(
        Panel(
            renderable = dashboardGroup,
            border_style = "bright_cyan",
            box = box.DOUBLE,
            padding = (1, 2)
        )
    )
    console.print("")
