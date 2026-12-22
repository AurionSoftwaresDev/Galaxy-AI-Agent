import asyncio
import sys
import time
from typing import Any

import questionary
from prompt_toolkit.styles import Style
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich.text import Text

from source.agent.agent import getCurrentProviderAndModel, switchAgentModel
from source.provider.modelCatalog import getProviderModelCatalog
from source.terminal.ui.context import terminalUI
from source.utils.logger import logger

console : Console = Console()

MODEL_LIMIT_KEYWORDS : tuple[
    str,
    ...
] = (
    "quota",
    "resource_exhausted",
    "resource exhausted",
    "insufficient_quota",
    "quota exceeded",
    "billing",
    "model capacity",
    "high demand",
    "rate limit",
    "rate_limit",
    "rate-limit",
    "too many requests",
    "429",
    "limit reached",
    "requests per minute",
    "tokens per minute",
    "exhausted",
    "overloaded",
)

MODEL_LIMIT_EXCEPTION_NAMES : tuple[
    str,
    ...
] = (
    "ResourceExhausted",
    "TooManyRequests",
    "RateLimitError",
)


def isModelLimitError(
    error : BaseException,
) -> bool:

    visited : set[int] = set()

    stack : list[BaseException] = [
        error,
    ]

    while stack:

        current = stack.pop()

        if id(
            current,
        ) in visited:

            continue

        visited.add(
            id(
                current,
            ),
        )

        className = type(
            current,
        ).__name__

        if className in MODEL_LIMIT_EXCEPTION_NAMES:

            return True

        for attr in ("status_code", "code", "status"):

            if getattr(
                current,
                attr,
                None,
            ) == 429:

                return True

        responseObj = getattr(
            current,
            "response",
            None,
        )

        if responseObj is not None and getattr(
            responseObj,
            "status_code",
            None,
        ) == 429:

            return True

        combinedText = f"{current!s} {current!r}".lower()

        if any(keyword in combinedText for keyword in MODEL_LIMIT_KEYWORDS):

            return True

        if current.__cause__ is not None:

            stack.append(
                current.__cause__,
            )

        if current.__context__ is not None:

            stack.append(
                current.__context__,
            )

    return False


def getOrderedModelOptions(
    active_provider : str,
    active_model : str,
    exhausted_models : set[
        tuple[
            str,
            str
        ]
    ] | None = None,
) -> list[
    tuple[
        str,
        str
    ]
]:

    exhaustedSet = exhausted_models or set()

    modelCatalog, _ = getProviderModelCatalog()

    allOptions : list[
        tuple[
            str,
            str
        ]
    ] = [(providerName, modelName)
                                         for providerName, providerModels in modelCatalog.items()
                                         for modelName in providerModels]

    activeOption = (active_provider, active_model)

    if activeOption not in allOptions:

        allOptions.insert(
            0,
            activeOption,
        )

    availableAlternatives : list[
        tuple[
            str,
            str
        ]
    ] = []

    currentOrOther : list[
        tuple[
            str,
            str
        ]
    ] = []

    exhaustedList : list[
        tuple[
            str,
            str
        ]
    ] = []

    for option in allOptions:

        if option in exhaustedSet:

            exhaustedList.append(
                option,
            )

        elif option == (active_provider, active_model):

            currentOrOther.append(
                option,
            )

        else:

            availableAlternatives.append(
                option,
            )

    return availableAlternatives + currentOrOther + exhaustedList


def _loadModelOptions(
    active_provider : str,
    active_model : str,
    exhausted_models : set[
        tuple[
            str,
            str
        ]
    ],
) -> list[
    tuple[
        str,
        str
    ]
]:

    terminalUI.start()
    
    terminalUI.loading(
        loading_message = "Loading configured and account-visible models...",
    )

    try:

        return getOrderedModelOptions(
            active_provider = active_provider,
            active_model = active_model,
            exhausted_models = exhausted_models,
        )

    finally:

        terminalUI.finish()


def _renderModelChangeDialogPanel(
    reason : str,
    active_provider : str,
    active_model : str,
    model_options : list[
        tuple[
            str,
            str
        ]
    ],
    exhausted_models : set[
        tuple[
            str,
            str
        ]
    ],
    error_message : str = "",
) -> None:

    infoText = Text()

    if reason == "limit_reached":

        infoText.append(
            "Model Limit Reached!\n",
            style = "bold yellow",
        )

        infoText.append(
            f"Current model ({active_provider}: {active_model}) cannot continue.\n",
            style = "white",
        )

        if error_message:

            trimmedError = (
                error_message[:180] +
                            "..."
                if len(
                    error_message,
                ) > 180 else error_message
            )

            infoText.append(
                f"Details: {trimmedError}\n",
                style = "dim red",
            )

        infoText.append(
            "Select another model below to switch and continue automatically.",
            style = "cyan",
        )

        panelTitle = "[bold yellow]Model Limit Reached - Change Model Dialog[/bold yellow]"

        borderStyle = "yellow"

    else:

        infoText.append(
            "Change Active AI Agent Model\n",
            style = "bold cyan",
        )

        infoText.append(
            f"Currently active: {active_provider}: {active_model}",
            style = "white",
        )

        panelTitle = "[bold cyan]Change AI Agent Model Dialog[/bold cyan]"

        borderStyle = "cyan"

    modelTable : Table = Table(
        show_header = True,
        header_style = "bold cyan",
        box = box.ROUNDED,
        expand = True,
    )

    modelTable.add_column(
        header = "No.",
        style = "bold yellow",
        justify = "center",
    )

    modelTable.add_column(
        header = "Provider",
        style = "magenta",
    )

    modelTable.add_column(
        header = "Model",
        style = "green",
    )

    modelTable.add_column(
        header = "Status",
        justify = "center",
    )

    for index, (
        providerName,
        modelName,
    ) in enumerate(
        model_options,
        start = 1,
    ):

        if (providerName, modelName) in exhausted_models:

            statusLabel = "[bold red]Limit Reached[/bold red]"

        elif (providerName, modelName) == (active_provider, active_model):

            statusLabel = "[bold green]Active[/bold green]"

        else:

            statusLabel = "[cyan]Available[/cyan]"

        modelTable.add_row(
            str(
                index,
            ),
            providerName,
            modelName,
            statusLabel,
        )

    console.print(
        "",
    )

    console.print(
        Panel(
            renderable = infoText,
            title = panelTitle,
            border_style = borderStyle,
            box = box.ROUNDED,
            padding = (
                1,
                2
            ),
            expand = True,
        ),
    )

    console.print(
        modelTable,
    )


def _buildQuestionaryChoices(
    model_options : list[
        tuple[
            str,
            str
        ]
    ],
    active_provider : str,
    active_model : str,
    exhausted_models : set[
        tuple[
            str,
            str
        ]
    ],
) -> list[questionary.Choice]:

    choices : list[questionary.Choice] = []

    for providerName, modelName in model_options:

        tags : list[str] = []

        if (providerName, modelName) in exhausted_models:

            tags.append(
                "Limit Reached",
            )

        if (providerName, modelName) == (active_provider, active_model):

            tags.append(
                "Active",
            )

        suffix = f"  ·  {' / '.join(tags)}" if tags else ""

        title = [
            (
                "class:provider",
                providerName,
            ),
            (
                "class:separator",
                "  ›  ",
            ),
            (
                "class:model",
                modelName,
            ),
        ]

        if suffix:

            title.append(
                (
                "class:limit" if
                (providerName, modelName) in exhausted_models else "class:active" if
                (providerName, modelName) == (active_provider, active_model) else "class:available",
                suffix,
            ),
            )

        description = (
            "Limit reached during this session"
            if (providerName,
                        modelName) in exhausted_models else "Currently active model" if
                       (providerName,
                        modelName) == (active_provider,
                                       active_model) else "Configured or account-visible model"
        )

        choices.append(
            questionary.Choice(
                title = title,
                value = (
                    providerName,
                    modelName
                ),
                description = description,
            ),
        )

    choices.append(
        questionary.Choice(
            title = "Cancel (Keep current model)",
            value = None,
        ),
    )

    return choices


def _modelPromptStyle() -> Style:

    return Style.from_dict(
        {
            "qmark" : "fg:#22d3ee bold",
            "question" : "bold fg:#e2e8f0",
            "answer" : "fg:#34d399 bold",
            "instruction" : "fg:#94a3b8 italic",
            "pointer" : "fg:#22d3ee bold",
            "highlighted" : "bg:#142336 fg:#f8fafc bold",
            "selected" : "fg:#34d399",
            "separator" : "fg:#64748b",
            "provider" : "fg:#c4b5fd bold",
            "model" : "fg:#e2e8f0",
            "active" : "fg:#34d399 bold",
            "limit" : "fg:#fb7185 bold",
            "available" : "fg:#38bdf8",
        },
    )


def _promptFallbackSelection(
    model_options : list[
        tuple[
            str,
            str
        ]
    ],
) -> tuple[
    str,
    str
] | None:

    validChoices : list[str] = [str(
        i,
    ) for i in range(
        len(
            model_options,
        ) + 1,
    )]

    defaultChoice = "1" if model_options else "0"

    selectedIndex : str = Prompt.ask(
        prompt = "[bold cyan]Enter model number (0 to cancel)[/bold cyan]",
        choices = validChoices,
        default = defaultChoice,
    )

    if selectedIndex == "0":

        return None

    return model_options[int(
        selectedIndex,
    ) - 1]


def _applySelectedModel(
    selected_provider : str,
    selected_model : str,
) -> tuple[
    str,
    str
]:

    terminalUI.start()

    terminalUI.loading(
        loading_message = f"Switching to {selected_provider}: {selected_model}...",
    )

    switchedProvider, switchedModel = switchAgentModel(
        provider_name = selected_provider,
        model_name = selected_model,
    )

    time.sleep(
        0.25,
    )

    terminalUI.completed()

    terminalUI.finish()

    console.print(
        f"[bold green]✔ Model switched to {switchedProvider}: {switchedModel}[/bold green]",
    )

    logger.info(
        f"AI Agent model switched to {switchedProvider}: {switchedModel}",
    )

    return (switchedProvider, switchedModel)


async def showModelChangeDialogAsync(
    reason : str = "limit_reached",
    error_message : str = "",
    exhausted_models : set[
        tuple[
            str,
            str
        ]
    ] | None = None,
) -> tuple[
    str,
    str
] | None:

    terminalUI.finish()

    exhaustedSet : set[
        tuple[
            str,
            str
        ]
    ] = set(
        exhausted_models or set(),
    )

    activeProvider, _, activeModel = getCurrentProviderAndModel()

    if reason == "limit_reached" and activeModel != "Unknown Model":

        exhaustedSet.add(
            (activeProvider, activeModel),
        )

    modelOptions = await asyncio.to_thread(
        _loadModelOptions,
        activeProvider,
        activeModel,
        exhaustedSet,
    )

    if not modelOptions:

        console.print(
            "[bold red]No alternative models configured![/bold red]",
        )

        return None

    while True:

        _renderModelChangeDialogPanel(
            reason = reason,
            active_provider = activeProvider,
            active_model = activeModel,
            model_options = modelOptions,
            exhausted_models = exhaustedSet,
            error_message = error_message,
        )

        selectedChoice : Any = None

        try:

            if sys.stdin is not None and sys.stdin.isatty():

                choices = _buildQuestionaryChoices(
                    model_options = modelOptions,
                    active_provider = activeProvider,
                    active_model = activeModel,
                    exhausted_models = exhaustedSet,
                )

                selectedChoice = await questionary.select(
                    "Choose a model to switch to:",
                    choices = choices,
                    pointer = ">",
                    style = _modelPromptStyle(),
                    use_search_filter = True,
                    use_jk_keys = False,
                    instruction = "Type to filter · ↑/↓ to move · Enter to select · Ctrl+C to cancel",
                ).ask_async()

            else:

                selectedChoice = _promptFallbackSelection(
                    modelOptions,
                )

        except Exception as promptError:

            logger.warning(
                f"Interactive arrow-key dialog fallback triggered: {promptError}",
            )

            selectedChoice = _promptFallbackSelection(
                modelOptions,
            )

        if selectedChoice is None:

            console.print(
                "[yellow]Model change cancelled.[/yellow]",
            )

            return None

        if (
            not isinstance(
                selectedChoice,
                tuple,
            ) or
            len(
                selectedChoice,
            ) != 2 or
            not all(isinstance(
                item,
                str,
            ) for item in selectedChoice)
        ):

            logger.warning(
                f"Invalid model selection received: {selectedChoice!r}",
            )

            console.print(
                "[yellow]Invalid model selection. Please try again.[/yellow]",
            )

        selectedProvider, selectedModel = selectedChoice

        try:

            return _applySelectedModel(
                selected_provider = selectedProvider,
                selected_model = selectedModel,
            )

        except Exception as switchError:

            terminalUI.finish()

            logger.error(
                f"Failed to switch to {selectedProvider}: {selectedModel}. "
                f"Error: {switchError}",
            )

            console.print(
                f"\n[bold red]Could not activate {selectedProvider} ({selectedModel}):[/bold red] "
                f"{switchError}\n"
                "[yellow]Please select another model or cancel.[/yellow]",
            )


def showModelChangeDialogSync(
    reason : str = "manual",
    error_message : str = "",
    exhausted_models : set[
        tuple[
            str,
            str
        ]
    ] | None = None,
) -> tuple[
    str,
    str
] | None:

    terminalUI.finish()

    exhaustedSet : set[
        tuple[
            str,
            str
        ]
    ] = set(
        exhausted_models or set(),
    )

    activeProvider, _, activeModel = getCurrentProviderAndModel()

    modelOptions = _loadModelOptions(
        active_provider = activeProvider,
        active_model = activeModel,
        exhausted_models = exhaustedSet,
    )

    if not modelOptions:

        console.print(
            "[bold red]No models configured![/bold red]",
        )

        return None

    while True:

        _renderModelChangeDialogPanel(
            reason = reason,
            active_provider = activeProvider,
            active_model = activeModel,
            model_options = modelOptions,
            exhausted_models = exhaustedSet,
            error_message = error_message,
        )

        selectedChoice : Any = None

        try:

            inRunningLoop = False

            try:

                asyncio.get_running_loop()

                inRunningLoop = True

            except RuntimeError:

                inRunningLoop = False

            if not inRunningLoop and sys.stdin is not None and sys.stdin.isatty():

                choices = _buildQuestionaryChoices(
                    model_options = modelOptions,
                    active_provider = activeProvider,
                    active_model = activeModel,
                    exhausted_models = exhaustedSet,
                )

                selectedChoice = questionary.select(
                    "Choose a model to switch to:",
                    choices = choices,
                    pointer = ">",
                    style = _modelPromptStyle(),
                    use_search_filter = True,
                    use_jk_keys = False,
                    instruction = "Type to filter · ↑/↓ to move · Enter to select · Ctrl+C to cancel",
                ).ask()

            else:

                selectedChoice = _promptFallbackSelection(
                    modelOptions,
                )

        except Exception as promptError:

            logger.warning(
                f"Interactive arrow-key dialog fallback triggered: {promptError}",
            )

            selectedChoice = _promptFallbackSelection(
                modelOptions,
            )

        if selectedChoice is None:

            console.print(
                "[yellow]Model change cancelled.[/yellow]",
            )

            return None

        selectedProvider, selectedModel = selectedChoice

        try:

            return _applySelectedModel(
                selected_provider = selectedProvider,
                selected_model = selectedModel,
            )

        except Exception as switchError:

            terminalUI.finish()

            logger.error(
                f"Failed to switch to {selectedProvider}: {selectedModel}. "
                f"Error: {switchError}",
            )

            console.print(
                f"\n[bold red]Could not activate {selectedProvider} ({selectedModel}):[/bold red] "
                f"{switchError}\n"
                "[yellow]Please select another model or cancel.[/yellow]",
            )
