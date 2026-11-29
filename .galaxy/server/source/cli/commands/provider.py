
import time

from rich.align import Align
from rich.console import Console
from rich.live import Live
from rich.table import Table

from source.agent.agent import getAgent, getLLMProviderModel
from source.provider.models import models
from source.provider.providers import providers
from source.utils.extractProvider import extractProvider


def provider() -> Align:

    currentProvider, currentModelName = extractProvider(
        agent = getAgent(),
        llmProviderModel = getLLMProviderModel()
    )

    providerEntries : list[str] = list(providers)

    modelEntries : list[tuple[str, str]] = [
        (providerName, modelName)
        for providerName, providerModels in models.items()
        for modelName in providerModels
    ]

    maximumListLength : int = max(
        len(providerEntries),
        len(modelEntries),
        1
    )

    providersConfigurationGridTable : Table = Table(
        title = "[bold cyan]AI Agent LLM Providers and Models Configurations List[/bold cyan]",
        padding = (0, 2, 0, 2),
        collapse_padding = True,
        show_lines = True
    )

    # Columns configuration definitions.
    providersConfigurationGridTable.add_column(
        header = "Available Providers",
        style = "green",
        justify = "center"
    )

    providersConfigurationGridTable.add_column(
        header = "Available Models",
        style = "blue",
        justify = "center"
    )

    providersConfigurationGridTable.add_column(
        header = "Current Active Provider",
        style = "magenta bold",
        justify = "center"
    )

    providersConfigurationGridTable.add_column(
        header = "Current Active Model",
        style = "yellow bold",
        justify = "center"
    )

    terminalConsole : Console = Console()

    terminalConsole.print("")

    with Live(
        Align.center(providersConfigurationGridTable),
        console = terminalConsole,
        refresh_per_second = 10
    ) as liveRenderer:

        for index in range(maximumListLength):

            time.sleep(0.3)

            providerValue: str = (
                providerEntries[index]
                if index < len(providerEntries)
                else ""
            )

            modelValue: str = (
                f"{modelEntries[index][0]}: {modelEntries[index][1]}"
                if index < len(modelEntries)
                else ""
            )

            activeProviderValue: str = (
                currentProvider
                if index == 0
                else ""
            )

            activeModelValue: str = (
                currentModelName
                if index == 0
                else ""
            )

            providersConfigurationGridTable.add_row(
                providerValue,
                modelValue,
                activeProviderValue,
                activeModelValue
            )

            liveRenderer.update(
                Align.center(providersConfigurationGridTable)
            )

    centeredAlignedProvidersGridTable: Align = Align.center(
        providersConfigurationGridTable
    )

    return centeredAlignedProvidersGridTable
