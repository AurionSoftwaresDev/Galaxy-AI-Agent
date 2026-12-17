from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)
from rich.table import Table
from rich.text import Text

DownloadProgressCallback = Callable[[int, int | None], None]
DownloadOperation = Callable[[DownloadProgressCallback], bool]


@dataclass(frozen = True)
class DownloadItem:
    
    name : str
    
    operation : DownloadOperation


@dataclass(frozen = True)
class DownloadCLITheme:
    
    accent : str = "bright_cyan"
    
    success : str = "bright_green"
    
    failure : str = "bright_red"
    
    border : str = "cyan"
    
    icon : str = "✦"


class DownloadCLI:
    
    """Reusable, themeable Rich interface for sequential file downloads."""

    def __init__(
        self,
        title : str,
        items : Sequence[DownloadItem],
        description : str = "",
        console : Console | None = None,
        theme : DownloadCLITheme | None = None,
    ) -> None:
        
        self.title = title
        
        self.items = tuple(items)
        
        self.description = description
        
        self.console = console or Console()
        
        self.theme = theme or DownloadCLITheme()

    def run(self) -> bool:
        
        if not self.items:
            
            self.console.print("[yellow]No download items were provided.[/yellow]")
            
            return False

        heading = Text(f"{self.theme.icon}  {self.title}", style = f"bold {self.theme.accent}")
        
        rows : list[tuple[DownloadItem, bool]] = []
        
        with Progress(
            SpinnerColumn(style = self.theme.accent),
            TextColumn("[bold]{task.description}[/bold]"),
            BarColumn(complete_style = self.theme.success,
                      finished_style = self.theme.success),
            DownloadColumn(),
            TransferSpeedColumn(),
            TimeRemainingColumn(),
            console = self.console,
            transient = False,
        ) as progress:
            
            for item in self.items:
                
                task_id = progress.add_task(item.name, total = None)

                def report(downloaded : int, total : int | None, task_id : int = task_id) -> None:
                    
                    progress.update(task_id, completed = downloaded, total = total)

                try:
                    
                    succeeded = item.operation(report)
                
                except Exception as error:
                    
                    succeeded = False
                    
                    self.console.print(Text(f"{item.name}: {error}", style = self.theme.failure))

                rows.append((item, succeeded))
                
                task = progress.tasks[task_id]
                
                completed = task.total if task.total is not None else task.completed
                
                progress.update(
                    task_id,
                    description = f"{'✓' if succeeded else '✗'}  {item.name}",
                    completed = completed,
                    total = task.total if task.total is not None else completed,
                )

        result_table = Table(box = box.SIMPLE, show_header = False, expand = True)
        
        result_table.add_column("Resource", style = "bold white")
        
        result_table.add_column("Result", justify = "right")
        
        for item, succeeded in rows:
            
            result_table.add_row(
                item.name,
                f"[{self.theme.success}]READY[/]"
                if succeeded else f"[{self.theme.failure}]FAILED[/]",
            )

        body = Table.grid(expand = True)
        
        if self.description:
            
            body.add_row(Text(self.description, style = "dim"))
        
        body.add_row(result_table)
        
        all_succeeded = all(succeeded for _item, succeeded in rows)
        
        self.console.print(
            Panel(
                body,
                title = heading,
                border_style = self.theme.border,
                box = box.ROUNDED,
                padding = (1,
                         2),
            )
        )
        
        return all_succeeded
