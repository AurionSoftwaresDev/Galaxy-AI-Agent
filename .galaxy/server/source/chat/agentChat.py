import asyncio
import sys
import warnings

from langchain.messages import AIMessageChunk, HumanMessage, ToolMessage
from rich.console import Console
from rich.rule import Rule

from source.agent.agent import getAgent, getCurrentProviderAndModel
from source.chat.textExtractor import extractTextFromContent
from source.cli.cli import CLI
from source.cli.commandRegistry import COMMAND_REGISTRY
from source.memory.agentMemory import (
    loadMessagesFromAgentMemory,
    saveMessagesInAgentMemory,
)
from source.tools.features.imageGeneration import extract_image_ids
from source.utils.logger import logger
from source.utils.Terminal.modelChangeDialog import (
    isModelLimitError,
    showModelChangeDialogAsync,
)
from source.utils.Terminal.TerminalContextShared import terminalUI

warnings.filterwarnings(
    action = "ignore",
    message = "Model .* uses fixed sampling defaults.*",
    category = UserWarning
)

console         : Console              =   Console()
cli             : CLI                  =   CLI()

exhaustedModels : set[tuple[str, str]] = set()

_promptSession = None

def _getPromptSession():

    global _promptSession

    if _promptSession is not None:

        return _promptSession

    try:

        from prompt_toolkit import PromptSession
        from prompt_toolkit.completion import WordCompleter
        from prompt_toolkit.history import InMemoryHistory

        commandWords = sorted(set(COMMAND_REGISTRY.keys()) | {"quit-agent"})
        completer = WordCompleter(commandWords, ignore_case = True, sentence = True)

        _promptSession = PromptSession(
            history = InMemoryHistory(),
            completer = completer,
            complete_while_typing = False
        )

        return _promptSession

    except Exception:

        return None


async def _readUserPromptAsync() -> str:

    activeProvider, _, activeModel = getCurrentProviderAndModel()

    while True:

        console.print(Rule(style = "dim cyan"))
        console.print(
            f"[dim cyan]╭─[/dim cyan] [bold cyan]Galaxy[/bold cyan] "
            f"[dim]•[/dim] [magenta]{activeProvider}[/magenta][dim]:[/dim][green]{activeModel}[/green] "
            f"[dim]• /help • /change-model[/dim]"
        )

        try:

            useInteractiveSession = (
                sys.stdin is not None
                and sys.stdin.isatty()
            )

            if useInteractiveSession:

                session = _getPromptSession()

                if session is not None:

                    userPrompt = await session.prompt_async("╰─❯ ")

                else:

                    console.print("[bold cyan]╰─❯ [/bold cyan]", end = "")
                    userPrompt = input()

            else:

                console.print("[bold cyan]╰─❯ [/bold cyan]", end = "")
                userPrompt = input()

            if userPrompt.strip() == "":

                continue

            return userPrompt

        except KeyboardInterrupt:

            console.print("[dim]Input cleared. Type /exit or quit-agent to close.[/dim]")
            continue

        except EOFError:

            return "quit-agent"


async def runAgentTurn(userPrompt : str) -> str:

    """
        Runs ONE normal Agent turn for `userPrompt`: loads the shared agent
        memory, streams the response to the terminal, saves the exchange in
        agent memory and returns the final response text.

        Used by chat() and by speech mode so both share one Agent flow.
    """

    oldHistory : list[dict[str, str]] = (
        loadMessagesFromAgentMemory()
    )

    messages = [
        {
            "role": message["role"],
            "content": message["content"]
        }
        for message in oldHistory[-40:]
    ]

    messages.append(
        HumanMessage(
            content = userPrompt
        )
    )

    finalAgentResponse : str = ""
    generatedImageIds : list[str] = []

    try:

        while True:

            finalAgentResponse = ""

            activeAgent = getAgent()
            activeProvider, _, activeModel = getCurrentProviderAndModel()

            terminalUI.setModelContext(
                provider_name = activeProvider,
                model_name = activeModel
            )

            try:

                terminalUI.start()
                terminalUI.thinking()

                async for token, metadata in activeAgent.astream(
                    {
                        "messages": messages
                    },
                    stream_mode = "messages"
                ):

                    if isinstance(token, ToolMessage):

                        logger.debug(f"TOOL MESSAGE : { token }")

                        terminalUI.toolCompleted()
                        # Keep the image IDs so the CLI can render the artifact after streaming.
                        generatedImageIds.extend(extract_image_ids(token.content))

                    if isinstance(token, AIMessageChunk):

                        logger.debug(f"AI Chunk Message : { token }")

                        logger.info(f"AI Response Metadata : { metadata } ")

                        toolCallChunks = token.tool_call_chunks

                        if toolCallChunks:

                            toolName = toolCallChunks[0]["name"]

                            if toolName:

                                terminalUI.toolStarted(toolName = toolName)

                        text = extractTextFromContent(content = token.content)

                        if text:

                            terminalUI.printResponseChunk(
                                text = text
                            )

                            finalAgentResponse += text

                exhaustedModels.discard((activeProvider, activeModel))

                for image_id in dict.fromkeys(generatedImageIds):

                    marker = f"[[GALAXY_IMAGE:{image_id}]]"
                    if marker not in finalAgentResponse:

                        # Persist the artifact reference with the assistant message for later chats.
                        finalAgentResponse += f"\n{marker}"

                terminalUI.finishResponse()
                terminalUI.showGeneratedImages(list(dict.fromkeys(generatedImageIds)))

                break

            except asyncio.CancelledError:

                raise

            except KeyboardInterrupt:

                terminalUI.finish()

                console.print("\n[bold yellow]Generation interrupted by user.[/bold yellow]")

                break

            except Exception as error:

                terminalUI.finish()

                errorMessage : str = str(error)
                errorType : str = type(error).__name__

                logger.error(
                    f"AI Agent Streaming Failed. "
                    f"Exception: {errorType}: {errorMessage}"
                )

                if isModelLimitError(error):

                    if activeModel != "Unknown Model":

                        exhaustedModels.add((activeProvider, activeModel))

                    selectedModelInfo = await showModelChangeDialogAsync(
                        reason = "limit_reached",
                        error_message = errorMessage,
                        exhausted_models = exhaustedModels
                    )

                    if selectedModelInfo is not None:

                        newProvider, newModel = selectedModelInfo

                        console.print(
                            f"\n[bold cyan]Retrying your request with {newProvider}: {newModel}...[/bold cyan]"
                        )

                        continue

                    console.print(
                        "\n[bold yellow]Model change cancelled. You can type /change-model anytime to switch models.[/bold yellow]"
                    )

                    break

                else:

                    console.print(
                        f"\n[bold red]AI Agent Error:[/bold red] { errorMessage }"
                    )

                    break

    finally:

        terminalUI.finish()

    if len(finalAgentResponse.strip()) > 0:

        saveMessagesInAgentMemory(role = "user", content = userPrompt)

        saveMessagesInAgentMemory(role = "assistant", content = finalAgentResponse)

    return finalAgentResponse


async def chat() -> bool:

    userPrompt : str = await _readUserPromptAsync()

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
