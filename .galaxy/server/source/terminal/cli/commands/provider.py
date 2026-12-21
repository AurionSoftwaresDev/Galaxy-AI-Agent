
from rich.align import Align
from rich.console import Console
from rich.table import Table

from source.agent.agent import getAgent, getLLMProviderModel
from source.provider.modelCatalog import getProviderModelCatalog
from source.utils.extractProvider import extractProvider


def provider() -> Align:

    currentProvider, currentModelName = extractProvider(
        agent = getAgent(),
        llmProviderModel = getLLMProviderModel()
    )

    modelCatalog, providerStatuses = getProviderModelCatalog()

    providerEntries : list[str] = []

    for providerName in modelCatalog:

        status = providerStatuses.get(providerName, {})
        statusLabel = (
            "Ready"
            if status.get("success")
            else "Not configured"
            if status.get("status") == "not_configured"
            else "API unavailable"
            if status.get("status") in ("provider_http_error", "connection_error")
            else "Configured models"
        )
        providerEntries.append(f"{providerName} · {statusLabel}")

    modelEntries : list[tuple[str, str]] = [
        (providerName, modelName)
        for providerName, providerModels in modelCatalog.items()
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

    for index in range(maximumListLength):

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

    centeredAlignedProvidersGridTable: Align = Align.center(
        providersConfigurationGridTable
    )

    terminalConsole.print(centeredAlignedProvidersGridTable)

    return centeredAlignedProvidersGridTable
