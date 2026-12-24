import os

from dotenv import dotenv_values
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from source.config.RootPaths import ROOT_PATH
from source.config.toolConfigurations.systemDashboardConfig import (
    SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS,
    SYSTEM_DASHBOARD_ENV_SECTIONS,
)
from source.security.credentialStore import (
    encrypted_names,
    get_credential,
    legacy_env_values,
    remove_credential,
    set_credential,
)


def environmentKeys(
    *arguments : str,
) -> Table | str:
    
    """Inspect and manage allowlisted Galaxy environment keys."""

    args = list(
        arguments,
    )

    show_values = "--show" in args

    args = [arg for arg in args if arg != "--show"]

    legacy_values = dotenv_values(
        str(
            ROOT_PATH / ".env",
        ),
    )
    
    values = {
        key: get_credential(
        key,
    ) or os.getenv(
        key,
    ) or legacy_values.get(
        key,
    ) or ""
        for key in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS
    }

    action = args[0] if args else "status"

    if action == "set":

        if len(
            args,
        ) < 3 or args[1] not in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS:

            return _notice(
                "Invalid environment key request",
                "[yellow]Usage:[/yellow] /env-keys set KEY VALUE\n[dim]KEY must be an allowlisted setting.[/dim]",
                "yellow",
            )

        key, value = args[1], " ".join(
            args[2:],
        )

        set_credential(
            key,
            value,
        )
        
        os.environ[key] = value

        return _notice(
            "Environment setting saved",
            f"[bold white]{key}[/bold white] was saved.\n[dim]Some integrations may need a backend restart.[/dim]",
            "green",
        )

    if action == "remove":

        if len(
            args,
        ) != 2 or args[1] not in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS:

            return _notice(
                "Invalid environment key request",
                "[yellow]Usage:[/yellow] /env-keys remove KEY\n[dim]KEY must be an allowlisted setting.[/dim]",
                "yellow",
            )

        key = args[1]

        remove_credential(
            key,
        )
        
        legacy = legacy_values.get(
            key,
        )
        
        if legacy is None:
            
            os.environ.pop(
                key,
                None,
            )
        
        else:
            
            os.environ[key] = str(
                legacy,
            )

        return _notice(
            "Environment setting removed",
            f"[bold white]{key}[/bold white] was removed from the encrypted store." +
            (
                " Its legacy .env value was preserved."
                if legacy is not None else ""
            ),
            "bright_cyan",
        )

    if action == "migrate":
        
        legacy = legacy_env_values(
            ROOT_PATH / ".env",
            set(
                SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS,
            ),
        )
        
        already_stored = encrypted_names()
        
        pending = {name: value for name, value in legacy.items() if name not in already_stored}
        
        for name, value in pending.items():
            
            set_credential(
                name,
                value,
            )
            
            os.environ[name] = value
        
        return _notice(
            "Credentials encrypted",
            f"{len(pending)} legacy value(s) copied into the encrypted database. .env was preserved; delete it yourself only after reviewing it.",
            "green",
        )

    if action not in {
        "status",
        "list",
    }:

        return _notice(
            "Environment command guide",
            "[bold cyan]/env-keys[/bold cyan] [status|--show|set KEY VALUE|remove KEY|migrate]\n[dim]Aliases: /env-key, /keys[/dim]",
            "bright_cyan",
        )

    table = Table(
        title = "[bold bright_cyan]✦ Galaxy Environment · Configuration[/bold bright_cyan]",
        box = box.ROUNDED,
        border_style = "bright_cyan",
        header_style = "bold white",
        show_lines = True,
        padding = (
            0,
            1
        ),
    )

    table.add_column(
        "Group",
        style = "cyan",
    )

    table.add_column(
        "Key",
        style = "bold",
    )

    table.add_column(
        "Status",
        style = "green",
    )

    if show_values:

        table.add_column(
            "Value",
            style = "yellow",
        )

    for label, keys in SYSTEM_DASHBOARD_ENV_SECTIONS.values():

        for key in keys:

            if key not in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS:

                continue

            value = str(
                values.get(
                    key,
                ) or "",
            )

            row = [
                label,
                key,
                "[bold green]● Configured[/bold green]"
                if value.strip() else "[dim]○ Not configured[/dim]",
            ]

            if show_values:

                row.append(
                    value if value else "—",
                )

            table.add_row(
                *row,
            )

    Console().print(
        table,
    )

    if not show_values:

        Console().print(
            "[dim]Manage with /env-keys set KEY VALUE · /env-keys remove KEY · /env-keys migrate · /env-keys --show[/dim]",
        )

    return table


def _notice(
    title : str,
    message : str,
    color : str,
) -> str:

    Console().print(
        Panel(
            message,
            title = f"[bold bright_cyan]✦ Galaxy Environment · {title}[/bold bright_cyan]",
            border_style = color,
            box = box.ROUNDED,
            padding = (
                0,
                2
            ),
        ),
    )

    return ""
