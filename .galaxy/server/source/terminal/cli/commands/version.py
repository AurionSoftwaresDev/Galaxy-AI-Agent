import platform

from rich import box
from rich.align import Align
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from source.agent.agent import getCurrentProviderAndModel
from source.agent.agentTools import AGENT_TOOLS
from source.config.configs import getServerURL
from source.constants.agentInformations import agentName, agentVersion


def version() -> Panel:

    console : Console = Console()

    activeProvider, providerClass, activeModel = getCurrentProviderAndModel()

    versionTable : Table = Table(
        show_header = False,
        box = box.SIMPLE,
        padding = (0, 2),
        expand = True
    )

    versionTable.add_column(header = "Property", style = "bold cyan", justify = "left", no_wrap = True)
    versionTable.add_column(header = "Value", style = "white", justify = "left")

    versionTable.add_row("Application", f"[bold white]{agentName}[/bold white]")
    versionTable.add_row("Release Version", f"[bold green]{agentVersion}[/bold green]")
    versionTable.add_row("Active Provider", f"[bold magenta]{activeProvider}[/bold magenta] [dim]({providerClass})[/dim]")
    versionTable.add_row("Active Model", f"[bold green]{activeModel}[/bold green]")
    versionTable.add_row("Registered Tools", f"[bold yellow]{len(AGENT_TOOLS)} tools active[/bold yellow]")
    versionTable.add_row("Python Runtime", f"[cyan]{platform.python_version()}[/cyan]")
    versionTable.add_row("Platform", f"[white]{platform.system()} {platform.release()} ({platform.machine()})[/white]")
    versionTable.add_row("Server Endpoint", f"[dim]{getServerURL()}[/dim]")
    versionTable.add_row("Maintainer", "[bright_magenta]Aurion-Dev[/bright_magenta]")

    versionPanel : Panel = Panel(
        renderable = Align.center(versionTable),
        title = f"[bold bright_cyan]✦ {agentName} — Version & Runtime Info ✦[/bold bright_cyan]",
        subtitle = "[dim cyan]Type /providers or /change-model to manage models[/dim cyan]",
        border_style = "bright_cyan",
        box = box.ROUNDED,
        padding = (1, 2),
        expand = False
    )

    console.print("")
    console.print(Align.center(versionPanel))
    console.print("")

    return versionPanel