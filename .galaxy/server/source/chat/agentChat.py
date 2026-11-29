import asyncio
import warnings

from langchain.messages import AIMessageChunk, HumanMessage, ToolMessage
from rich.console import Console

from source.agent.agent import getAgent, getCurrentProviderAndModel
from source.chat.textExtractor import extractTextFromContent
from source.cli.cli import CLI
from source.memory.agentMemory import (
    loadMessagesFromAgentMemory,
    saveMessagesInAgentMemory,
)
from source.utils.agentUtils.startupUtils.typingAnimation import typingTextOnTerminal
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

console : Console           =   Console()
cli : CLI                   =   CLI()

exhaustedModels : set[tuple[str, str]] = set()


async def chat() -> bool:

    userPrompt : str

    while True:

        console.print(f"{'__' * 65}", style = "dim")

        console.print("User : ", end = "", style = "bold cyan")

        try:

            userPrompt = input()

            if userPrompt.strip() == "":

                continue

        except KeyboardInterrupt:

            continue 

        break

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

        if userPrompt.strip() == "quit-agent":

            typingTextOnTerminal("[+] Agent Shutdown...", speed = 0.03)

            logger.info("User Shutdown The AI Agent")

            return False

        oldHistory: list[dict[str, str]] = (
            loadMessagesFromAgentMemory()
        )

        messages = [
            {
                "role": message["role"],
                "content": message["content"]
            }
            for message in oldHistory
        ]

        messages.append(
            HumanMessage(
                content=userPrompt
            )
        )

        finalAgentResponse : str = ""

        try:

            while True:

                finalAgentResponse = ""

                activeAgent = getAgent()
                activeProvider, _, activeModel = getCurrentProviderAndModel()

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

                    terminalUI.finishResponse()

                    break

                except asyncio.CancelledError:

                    raise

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

            console.print(f"{'__' * 65}", style = "dim")

        print()

        if len(finalAgentResponse.strip()) > 0:

            saveMessagesInAgentMemory(role = "user", content = userPrompt)

            saveMessagesInAgentMemory(role = "assistant", content = finalAgentResponse)

        return True