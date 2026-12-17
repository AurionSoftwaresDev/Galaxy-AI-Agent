from rich.console import Console

from source.chat.agentTurn import exhaustedModels, runAgentTurn
from source.chat.promptInput import readUserPromptAsync
from source.terminal.cli.cli import CLI
from source.terminal.ui.modelChangeDialog import showModelChangeDialogAsync
from source.utils.logger import logger

console : Console = Console()
cli     : CLI     = CLI()

async def chat() -> bool:

    userPrompt : str = await readUserPromptAsync()

    userCommands : list[str] = cli.extractCommandFromUserPrompt(userPrompt)

    if userCommands:

        normalizedCommands : list[str] = [cmd.lower().strip() for cmd in userCommands]

        otherCommands : list[str] = [
            cmd for cmd in userCommands
            if cmd.lower().strip() not in ("/change-model", "/model")
        ]

        if otherCommands:

            cli.executeCLICommands(commands = otherCommands)

        if "/change-model" in normalizedCommands or "/model" in normalizedCommands:

            await showModelChangeDialogAsync(
                reason = "manual",
                exhausted_models = exhaustedModels
            )

        return True

    else:

        if userPrompt.strip().lower() in ("quit-agent", "exit", "quit"):

            console.print("[bold green]✔ Agent shutdown complete. Goodbye![/bold green]")

            logger.info("User Shutdown The AI Agent")

            return False

        await runAgentTurn(userPrompt = userPrompt)

        return True
