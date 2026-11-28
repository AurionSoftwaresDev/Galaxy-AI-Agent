import os
import warnings

from langchain.messages import AIMessageChunk, HumanMessage, ToolMessage
from rich.console import Console
from rich.prompt import Prompt
from rich.table import Table

from source.agent.agent import agent, setNewAgentProvider
from source.cli.cli import CLI
from source.memory.agentMemory import (
    loadMessagesFromAgentMemory,
    saveMessagesInAgentMemory,
)
from source.provider.llmProviders import llmProviders
from source.provider.models import models
from source.utils.agentUtils.startupUtils.typingAnimation import typingTextOnTerminal
from source.utils.logger import logger
from source.utils.Terminal.TerminalContextShared import terminalUI
from source.chat.textExtractor import extractTextFromContent

warnings.filterwarnings(
    action = "ignore",
    message = "Model .* uses fixed sampling defaults.*",
    category = UserWarning
)

console : Console           =   Console()
cli : CLI                   =   CLI()


async def chat() -> bool:

    userPrompt : str

    while True:

        console.print(f"{"__" * 65}", style = "dim")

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

        cli.executeCLICommands(commands = userCommands)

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

            terminalUI.start()
            terminalUI.thinking()

            async for token, metadata in agent.astream(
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

            terminalUI.finishResponse()

        except RuntimeError: pass

        except Exception as error:

            terminalUI.finish()

            errorMessage : str = str(error)
            errorType : str = type(error).__name__

            logger.error(
                f"AI Agent Streaming Failed. "
                f"Exception: {errorType}: {errorMessage}"
            )

            isModelLimitError : bool = any(
                keyword in errorMessage.lower()
                for keyword in (
                    "quota",
                    "resource_exhausted",
                    "insufficient_quota",
                    "quota exceeded",
                    "billing",
                    "model capacity",
                    "high demand",
                    "rate limit",
                    "rate_limit_exceeded",
                )
            )

            if isModelLimitError:

                console.print(
                    "\n[bold yellow]AI Agent: Model Limit Reached![/bold yellow]"
                )
            
                if models:

                    modelOptions: list[tuple[str, str]] = [
                        (providerName, modelName)
                        for providerName, providerModels in models.items()
                        for modelName in providerModels
                    ]

                    if modelOptions:

                        modelTable: Table = Table(
                            title = "Available Models",
                            show_header = True,
                            header_style = "bold cyan",
                        )

                        modelTable.add_column(
                            header = "No.",
                            style = "bold yellow",
                            justify = "center"
                        )

                        modelTable.add_column(
                            header = "Provider",
                            style = "magenta"
                        )

                        modelTable.add_column(
                            header = "Model",
                            style = "green"
                        )

                        for index, (providerName, modelName) in enumerate(
                            modelOptions,
                            start = 1
                        ):

                            modelTable.add_row(
                                str(index),
                                providerName,
                                modelName
                            )

                        console.print(modelTable)

                        selectedIndex : str = Prompt.ask(
                            prompt = "[bold cyan]Select another model[/bold cyan]",
                            choices = [
                                str(index)
                                for index in range(1, len(modelOptions) + 1)
                            ],
                            default = "1",
                        )

                        selectedProvider, selectedModel = modelOptions[
                            int(selectedIndex) - 1
                        ]

                        console.print(
                            f"\n[bold green]Selected Provider:[/bold green] "
                            f"{ selectedProvider }"
                        )

                        console.print(
                            f"[bold green]Selected Model:[/bold green] "
                            f"{ selectedModel }"
                        )

                        if selectedProvider == "Gemini":

                            newProvider = llmProviders.createGeminiLLMProvider(
                                model_name = selectedModel
                            )

                            setNewAgentProvider(newAgentProvider = newProvider)

                        elif selectedProvider == "Mistral":

                            newProvider = llmProviders.createMistralLLMProvider(
                                model_name = selectedModel
                            )

                            setNewAgentProvider(newAgentProvider = newProvider)

                        elif selectedProvider == "Ollama":

                            newProvider = llmProviders.createOllamaLLMProvider(
                                model_name = selectedModel
                            )

                            setNewAgentProvider(newAgentProvider = newProvider)
                
                        else:

                            console.print(
                                f"[bold red]Unsupported Provider : { selectedProvider }[/bold red]"
                            )

                            return False

                        console.print(
                            "[bold green]Changing Provider....[/bold green]"
                        )

                        terminalUI.start()
                        
                        terminalUI.loading(loading_message = "Changing Provider....")

                        terminalUI.completed()

                        return False

                    else:

                        console.print(
                            "[bold red]No alternative models available![/bold red]"
                        )

                else:

                    console.print(
                        "[bold red]No alternative models available![/bold red]"
                    )

            else:
                console.print(
                    f"\n[bold red]AI Agent Error:[/bold red] { errorMessage }"
                )

        finally:

            terminalUI.finish()

            console.print(f"{"__" * 65}", style = "dim")

        print()

        if len(finalAgentResponse) > 1:

            saveMessagesInAgentMemory(role = "user", content = userPrompt)

            saveMessagesInAgentMemory(role = "assistant", content = finalAgentResponse)

        return True