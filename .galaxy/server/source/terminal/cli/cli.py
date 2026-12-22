import difflib
import re
import shlex

from rich import box
from rich.console import Console
from rich.panel import Panel

from source.terminal.cli.commandRegistry import COMMAND_REGISTRY
from source.utils.logger import logger

console : Console = Console()


class CLI:

    def __init__(
        self,
    ):

        logger.info(
            "Initialized CLI",
        )

    def extractCommandFromUserPrompt(
        self,
        userPrompt : str,
    ) -> list[str]:

        strippedPrompt = userPrompt.lstrip()

        if not strippedPrompt.startswith(
            "/",
        ):

            return []

        try:
            
            parts = shlex.split(
                strippedPrompt,
                posix = False,
            )
        
        except ValueError:
            
            parts = strippedPrompt.split()
        
        commands : list[str] = [
            parts[0],
        ]
        
        if parts[0].lower() in {
            "/keys",
            "/env-key",
            "/env-keys",
        }:
            
            self._pending_command_args = parts[1:]
        
        else:
            
            self._pending_command_args = []

        logger.info(
            f"Extracted CLI COMMANDs From User Prompt : { commands }",
        )

        return commands

    def executeCLICommands(
        self,
        commands : list[str],
    ) -> str | dict[
        str,
        object
    ]:

        commandsOutput : dict[
            str,
            object
        ] = {}

        for command in commands:

            normalizedCommand = command.lower().strip()

            if normalizedCommand in COMMAND_REGISTRY:

                registryCommandExecuteFunction = COMMAND_REGISTRY[normalizedCommand]

                commandResponse = (
                    registryCommandExecuteFunction(
                        *getattr(
                            self,
                            "_pending_command_args",
                            [],
                        ),
                    )
                    if normalizedCommand in {
                        "/keys",
                        "/env-key",
                        "/env-keys",
                    } else registryCommandExecuteFunction()
                )

                if len(
                    commands,
                ) == 1:

                    return commandResponse

                commandsOutput[command] = commandResponse

            else:

                suggestions = difflib.get_close_matches(
                    word = normalizedCommand,
                    possibilities = COMMAND_REGISTRY.keys(),
                    n = 3,
                    cutoff = 0.4,
                )

                suggestionLine = (
                    f"\n[cyan]Did you mean:[/cyan] [bold green]{ ', '.join(suggestions) }[/bold green]"
                    if suggestions else ""
                )

                console.print(
                    Panel(
                        renderable = (
                        f"[bold yellow]Unknown command:[/bold yellow] [bold red]{ command }[/bold red]"
                        f"{ suggestionLine }\n"
                        "[dim]Type [bold green]/help[/bold green] to view all available commands.[/dim]"
                    ),
                        title = "[bold yellow]CLI Command Not Found[/bold yellow]",
                        border_style = "yellow",
                        box = box.ROUNDED,
                        padding = (
                            0,
                            2
                        ),
                    ),
                )

                commandsOutput[command] = None

        return commandsOutput
