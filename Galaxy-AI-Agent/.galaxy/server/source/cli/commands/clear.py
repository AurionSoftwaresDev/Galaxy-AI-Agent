import platform

from rich.console import Console
from rich.rule import Rule

from source.agent.agent import getCurrentProviderAndModel
from source.constants.agentInformations import agentName, agentVersion
from source.utils.helper import clearTerminalScreen


def clear():

    clearTerminalScreen(operatingSystem = platform.system())

    console = Console()
    activeProvider, _, activeModel = getCurrentProviderAndModel()

    console.print(
        Rule(
            title = (
                f"[bold cyan]{agentName} {agentVersion}[/bold cyan] "
                f"[dim]•[/dim] [magenta]{activeProvider}[/magenta][dim]:[/dim][green]{activeModel}[/green] "
                f"[dim]• Type /help[/dim]"
            ),
            style = "dim cyan"
        )
    )

    