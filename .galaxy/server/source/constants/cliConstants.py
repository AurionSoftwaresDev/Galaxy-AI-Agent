from collections.abc import Sequence

COMMANDS_LIST : list[
    tuple[
        str,
        str,
        str,
        str
    ]
] = [
    (
        "/help",
        "General",
        "Display this command reference menu with details and system shortcuts",
        "/help",
    ),
    (
        "/status",
        "Diagnostics",
        "Inspect system infrastructure, API gateway health & agent engine status",
        "/status",
    ),
    (
        "/tools",
        "Capabilities",
        "List all AI agent tools registered and active in the runtime engine",
        "/tools",
    ),
    (
        "/providers",
        "Configuration",
        "Display available LLM providers, models, and currently active engine",
        "/providers",
    ),
    (
        "/env-keys",
        "Configuration",
        "Review or manage allowlisted environment settings; alias: /env-key, /keys",
        "/env-keys [status|--show|set KEY VALUE|remove KEY|migrate]",
    ),
    (
        "/change-model",
        "Configuration",
        "Open interactive dialog to switch active LLM provider and model (alias: /model)",
        "/change-model",
    ),
    (
        "/model",
        "Configuration",
        "Alias for /change-model; switch the active provider and model",
        "/model",
    ),
    (
        "/version",
        "General",
        "Display release version, active model, and runtime environment details",
        "/version",
    ),
    (
        "/clear",
        "Utility",
        "Clear all previous content from the active terminal display screen",
        "/clear",
    ),
    (
        "/cleanup-logs",
        "Maintenance",
        "Safely clear old agent and server log files and reinitialize logging",
        "/cleanup-logs",
    ),
    (
        "/download-maplibre",
        "Maintenance",
        "Refresh the local MapLibre JavaScript and stylesheet with live download progress",
        "/download-maplibre",
    ),
    (
        "/maplibre",
        "Maintenance",
        "Alias for /download-maplibre; refresh local map assets",
        "/maplibre",
    ),
    (
        "/terminate-server",
        "Server",
        "Send shutdown sequence to stop the background FastAPI daemon Agent server",
        "/terminate-server",
    ),
    (
        "/start-server",
        "Server",
        "Send start sequence to start background FastAPI daemon Agent Server",
        "/start-server",
    ),
    (
        "/run-server",
        "Server",
        "Start the background FastAPI server without opening a terminal (alias: /start-server)",
        "/run-server",
    ),
    (
        "/exit",
        "Session",
        "Safely terminate the interactive AI agent session and close application",
        "/exit",
    ),
]

SHORTCUTS_LIST : list[
    tuple[
        str,
        str
    ]
] = [
    (
        "CTRL + C",
        "Stop the current streamed response; return to the CLI prompt",
    ),
    (
        "CTRL/CMD + ALT + SHIFT + C",
        "Switch to Chat Message Interactive Mode",
    ),
    (
        "CTRL/CMD + ALT + (SHIFT +) R",
        "Activate Voice / Audio Recognition System (press again to finish recording)",
    ),
    (
        "CTRL/CMD + ALT + S",
        "Stop Voice / Audio Recognition System",
    ),
    (
        "CTRL/CMD + ALT + Q",
        "Immediate Force Stop AI Agent Session",
    ),
    (
        "CTRL/CMD + SHIFT + L",
        "Clear Active Terminal Screen",
    ),
]


def _formatGridTable(
    headers : Sequence[str],
    rows : Sequence[Sequence[str]],
    alignments : Sequence[str],
) -> str:

    values = [
        list(
            headers,
        ),
        *[list(
            row,
        ) for row in rows],
    ]

    widths = [max(len(
        str(
            row[index],
        ),
    ) for row in values) for index in range(
        len(
            headers,
        ),
    )]

    def border() -> str:

        return "+" + "+".join("-" * (width + 2) for width in widths) + "+"

    def formatRow(
        row : Sequence[str],
    ) -> str:

        cells : list[str] = []

        for index, cell in enumerate(
            iterable = row,
        ):

            value = str(
                object = cell,
            )

            padding = widths[index] - len(
                value,
            )

            if alignments[index] == "center":

                left = padding // 2

                right = padding - left

            else:

                left = 0

                right = padding

            cells.append(
                " " + (" " * left) + value + (" " * right) + " ",
            )

        return "|" + "|".join(
            cells,
        ) + "|"

    separator = border()

    output = [
        separator,
        formatRow(
            row = headers,
        ),
        separator,
    ]

    output.extend(formatRow(
        row,
    ) for row in rows)

    output.append(
        separator,
    )

    return "\n".join(
        output,
    )


COMMANDS_LIST_TABLE : str = _formatGridTable(
    headers = (
        "Command",
        "Category",
        "Description",
        "Endpoint/Shortcut"
    ),
    rows = COMMANDS_LIST,
    alignments = (
        "center",
        "center",
        "left",
        "center"
    ),
)
SHORTCUTS_LIST_TABLE : str = _formatGridTable(
    headers = (
        "Shortcut Key",
        "Action Description"
    ),
    rows = SHORTCUTS_LIST,
    alignments = (
        "center",
        "left"
    ),
)
