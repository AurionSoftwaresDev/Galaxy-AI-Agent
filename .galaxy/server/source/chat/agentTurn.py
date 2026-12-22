import asyncio
import warnings

from langchain.messages import AIMessageChunk, HumanMessage, ToolMessage
from rich.console import Console

from source.agent.agent import getAgent, getCurrentProviderAndModel
from source.chat.textExtractor import extractTextFromContent
from source.memory.agentMemory import (
    loadMessagesFromAgentMemory,
    saveMessagesInAgentMemory,
)
from source.terminal.ui.context import terminalUI
from source.terminal.ui.modelChangeDialog import (
    isModelLimitError,
    showModelChangeDialogAsync,
)
from source.tools.features.imageGeneration import extract_image_ids
from source.utils.logger import logger

warnings.filterwarnings(
    action = "ignore",
    message = "Model .* uses fixed sampling defaults.*",
    category = UserWarning
)

console = Console()
exhaustedModels : set[tuple[str, str]] = set()

async def runAgentTurn(userPrompt : str) -> str:

    """
        Runs ONE normal Agent turn for `userPrompt`: loads the shared agent
        memory, streams the response to the terminal, saves the exchange in
        agent memory and returns the final response text.

        Used by chat() and by speech mode so both share one Agent flow.
    """

    oldHistory : list[dict[str, str]] = loadMessagesFromAgentMemory(messageLimit = 40)

    messages = [
        {
            "role": message["role"],
            "content": message["content"]
        }
        for message in oldHistory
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

            logger.info(
                f"Sending user prompt to active model "
                f"[{activeProvider} / {activeModel}] "
                f"({len(userPrompt)} characters)."
            )

            terminalUI.setModelContext(
                provider_name = activeProvider,
                model_name = activeModel
            )

            try:

                terminalUI.start()
                terminalUI.thinking()

                streamStarted = False

                async for token, _metadata in activeAgent.astream(
                    {
                        "messages": messages
                    },
                    stream_mode = "messages"
                ):

                    if not streamStarted:

                        logger.info(
                            f"Response stream started from active model "
                            f"[{activeProvider} / {activeModel}]."
                        )

                        streamStarted = True

                    if isinstance(token, ToolMessage):

                        logger.debug(f"Tool completed: {token.name}")

                        terminalUI.toolCompleted()
                        # Keep the image IDs so the CLI can render the artifact after streaming.
                        generatedImageIds.extend(extract_image_ids(token.content))

                    if isinstance(token, AIMessageChunk):

                        toolCallChunks = token.tool_call_chunks

                        if toolCallChunks:

                            toolName = next(
                                (
                                    chunk.get("name")
                                    for chunk in toolCallChunks
                                    if chunk.get("name")
                                ),
                                None,
                            )

                            if toolName:

                                logger.debug(f"Tool started: {toolName}")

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

                console.print("\n[bold yellow]Response stopped by you. Type a new message to continue.[/bold yellow]")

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
