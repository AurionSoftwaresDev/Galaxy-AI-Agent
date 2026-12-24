"""Readable CLI catalog for the registered agent tools."""

import re
import textwrap

from rich.console import Console
from rich.table import Table

from source.agent.agentTools import AGENT_TOOLS
from source.tools.features.mcpIntegration import get_registered_mcp_agent_tools


def _short_description(description: str, width: int = 84) -> str:
    text = re.sub(r"\s+", " ", description or "No description provided.").strip()
    if len(text) > width:
        text = text[: width - 1].rsplit(" ", 1)[0] + "…"
    return textwrap.fill(text, width=width)


def tools() -> Table:
    console = Console()
    catalog = [*AGENT_TOOLS, *get_registered_mcp_agent_tools()]
    table = Table(
        title=f"[bold cyan]Galaxy Agent Tools[/bold cyan] [dim]({len(catalog)} available)[/dim]",
        caption="Descriptions are shortened for quick scanning. Use the tool catalog in Desktop for full schemas.",
        header_style="bold bright_magenta",
        border_style="bright_blue",
        show_lines=True,
        padding=(0, 1),
        expand=True,
    )
    table.add_column("#", justify="right", style="dim", width=4, no_wrap=True)
    table.add_column("Tool", style="bold green", min_width=26, no_wrap=True)
    table.add_column("What it does", style="white", ratio=1)
    for index, item in enumerate(catalog, start=1):
        table.add_row(str(index), item.name, _short_description(item.description))
    console.print(table)
    return table
