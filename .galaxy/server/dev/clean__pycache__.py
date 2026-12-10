from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from time import perf_counter

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from rich.text import Text

console = Console()

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_TARGET = BASE_DIR / "source"

RUFF = shutil.which(cmd = "ruff")

OPERATION_RESULTS : list[dict] = []


def format_size(size : int) -> str:

    value = float(size)

    for unit in ("B", "KB", "MB", "GB", "TB"):

        if value < 1024 or unit == "TB":

            return f"{value:.2f} {unit}"

        value /= 1024

    return f"{value:.2f} TB"


def resolve_target(raw_path : str | None) -> Path:

    if raw_path is None:

        target = DEFAULT_TARGET

    else:

        supplied = Path(raw_path).expanduser()

        target = (supplied if supplied.is_absolute() else BASE_DIR / supplied)

    return target.resolve()


def run_ruff(
    arguments : list[str],
    label : str,
) -> tuple[int, float]:

    if not RUFF:

        raise FileNotFoundError("Ruff executable not found. Install it using: pip install ruff")

    start = perf_counter()

    with Progress(
            SpinnerColumn(),
            TextColumn(f"[cyan]{label}"),
            BarColumn(),
            TimeElapsedColumn(),
            console = console,
    ) as progress:

        task = progress.add_task(
            label,
            total = None,
        )

        result = subprocess.run(
            [RUFF, *arguments],
            capture_output = True,
            text = True,
            encoding = "utf-8",
            errors = "replace",
            check = False,
        )

        progress.update(
            task,
            total = 1,
            completed = 1,
        )

    elapsed = perf_counter() - start

    output = result.stdout.strip()
    errors = result.stderr.strip()

    if output:

        console.print(output)

    if errors:

        console.print(f"[red]{errors}[/red]")

    OPERATION_RESULTS.append({
        "operation" : label,
        "status" : ("SUCCESS" if result.returncode == 0 else "ISSUES" if result.returncode == 1 else "FAILED"),
        "time" : elapsed,
    })

    return result.returncode, elapsed


def sort_imports(target : Path) -> bool:

    console.print("\n[bold cyan]IMPORT ORGANIZER[/bold cyan]")

    console.print("[dim]Sorting imports using Ruff (I rules only)...[/dim]")

    code, _ = run_ruff(
        [
            "check",
            "--select",
            "I",
            "--fix",
            "--no-unsafe-fixes",
            "--output-format",
            "concise",
            str(target),
        ],
        "Sorting Python imports...",
    )

    if code == 0:

        console.print("[green]Imports organized successfully.[/green]")

        return True

    if code == 1:

        console.print("[yellow]Import sorting completed with remaining issues.[/yellow]")

        return True

    console.print("[red]Ruff import sorting failed.[/red]")

    return False


def check_issues(target : Path) -> bool:

    console.print("\n[bold cyan]RUFF ISSUE ANALYSIS[/bold cyan]")

    console.print("[dim]Checking Python files without modifying them...[/dim]")

    code, _ = run_ruff(
        [
            "check",
            "--output-format",
            "concise",
            str(target),
        ],
        "Analyzing Python issues...",
    )

    if code == 0:

        console.print("[green]No Ruff issues found.[/green]")

        return True

    if code == 1:

        console.print("[yellow]Ruff issues detected. No automatic fixes applied.[/yellow]")

        return False

    console.print("[red]Ruff issue analysis failed.[/red]")

    return False


def scan_cache(target : Path) -> list[Path]:

    if not target.exists():

        raise FileNotFoundError(f"Path does not exist: {target}")

    if not target.is_dir():

        raise NotADirectoryError(f"Not a directory: {target}")

    if target.is_symlink():

        raise ValueError("Symbolic links are not allowed.")

    found : list[Path] = []

    with Progress(
            SpinnerColumn(),
            TextColumn("[cyan]Scanning Python caches..."),
            BarColumn(),
            TimeElapsedColumn(),
            console = console,
    ) as progress:

        task = progress.add_task(
            "Scanning",
            total = None,
        )

        for path in target.rglob("__pycache__"):

            if path.is_symlink() or not path.is_dir():

                continue

            found.append(path)

            progress.advance(task)

    return found


def calculate_size(paths : list[Path]) -> int:

    total = 0

    for folder in paths:

        try:

            for item in folder.rglob("*"):

                if item.is_file() and not item.is_symlink():

                    try:

                        total += item.stat().st_size

                    except OSError:

                        pass

        except OSError:

            pass

    return total


def show_results(
    paths : list[Path],
    total_size : int,
    elapsed : float,
) -> None:

    table = Table(
        title = "CACHE SCAN RESULTS",
        box = box.ROUNDED,
        border_style = "cyan",
    )

    table.add_column("Metric", style = "cyan")
    table.add_column("Value", justify = "right", style = "bold")

    table.add_row(
        "Directories Found",
        str(len(paths)),
    )

    table.add_row(
        "Total Cache Size",
        format_size(total_size),
    )

    table.add_row(
        "Scan Duration",
        f"{elapsed:.4f}s",
    )

    console.print(table)


def cleanup(paths : list[Path], ) -> tuple[int, int, float]:

    removed = 0
    failed = 0

    start = perf_counter()

    with Progress(
            SpinnerColumn(),
            TextColumn("[cyan]Removing Python caches..."),
            BarColumn(),
            TimeElapsedColumn(),
            console = console,
    ) as progress:

        task = progress.add_task(
            "Cleanup",
            total = len(paths),
        )

        for folder in paths:

            try:

                shutil.rmtree(folder)

                removed += 1

            except OSError as error:

                failed += 1

                console.print(f"[red]Failed:[/red] {folder} ({error})")

            progress.advance(task)

    elapsed = perf_counter() - start

    return removed, failed, elapsed


def clean_ruff_cache() -> bool:

    console.print("\n[bold cyan]RUFF CACHE CLEANUP[/bold cyan]")

    console.print("[dim]Removing Ruff's cached data...[/dim]")

    code, _ = run_ruff(
        ["clean"],
        "Cleaning Ruff cache...",
    )

    if code == 0:

        console.print("[green]Ruff cache cleaned successfully.[/green]")

        return True

    console.print("[red]Ruff cache cleanup failed.[/red]")

    return False


def show_banner() -> None:

    banner = Text()

    banner.append(
        "SOURCE",
        style = "bold cyan",
    )

    banner.append(
        " CACHE CLEANER",
        style = "bold white",
    )

    banner.append(
        "\nv2.0.0  |  RUFF + PYTHON CACHE MANAGEMENT",
        style = "dim",
    )

    console.print(Panel(
        banner,
        border_style = "cyan",
        box = box.DOUBLE,
        padding = (1, 3),
    ))


def show_final_report() -> None:

    table = Table(
        title = "EXECUTION REPORT",
        box = box.ROUNDED,
        border_style = "cyan",
    )

    table.add_column("Operation", style = "cyan")
    table.add_column("Status")
    table.add_column("Time", justify = "right")

    for result in OPERATION_RESULTS:

        status = result["status"]

        color = {
            "SUCCESS" : "green",
            "ISSUES" : "yellow",
            "FAILED" : "red",
        }[status]

        table.add_row(
            result["operation"],
            f"[{color}]{status}[/{color}]",
            f'{result["time"]:.4f}s',
        )

    console.print(table)


def main() -> int:

    parser = argparse.ArgumentParser(
        prog = "cleaner",
        description = "Ruff Import Organizer and Python Cache Cleaner.",
    )

    parser.add_argument(
        "path",
        nargs = "?",
        default = None,
        help = "Target directory (default: project/source).",
    )

    parser.add_argument(
        "--check-issues",
        action = "store_true",
        help = "Run Ruff diagnostics without automatic lint fixes.",
    )

    args = parser.parse_args()

    show_banner()

    start = perf_counter()

    exit_code = 0
    cleanup_cancelled = False
    cache_removed = 0

    try:

        target = resolve_target(args.path)

        console.print(
            Panel(
                f"[bold]Target:[/bold] {target}\n"
                "[bold]Import Sorting:[/bold] Enabled\n"
                f"[bold]Issue Checking:[/bold] "
                f"{'Enabled' if args.check_issues else 'Disabled'}\n"
                "[bold]Python Cache:[/bold] __pycache__ only\n"
                "[bold]Ruff Cache:[/bold] Enabled",
                title = "CONFIGURATION",
                border_style = "blue",
            ))

        if not target.exists():

            raise FileNotFoundError(f"Path does not exist: {target}")

        if not target.is_dir():

            raise NotADirectoryError(f"Not a directory: {target}")

        if not sort_imports(target):

            exit_code = 1

        if args.check_issues:

            if not check_issues(target):

                exit_code = 1

        scan_start = perf_counter()

        paths = scan_cache(target)

        scan_elapsed = perf_counter() - scan_start

        OPERATION_RESULTS.append({
            "operation" : "Python Cache Scan",
            "status" : "SUCCESS",
            "time" : scan_elapsed,
        })

        total_size = calculate_size(paths)

        show_results(
            paths,
            total_size,
            scan_elapsed,
        )

        if not paths:

            console.print("[green]No __pycache__ directories found.[/green]")

        else:

            console.print("\n[bold yellow]Folders scheduled for deletion:[/bold yellow]")

            for folder in paths:

                console.print(f"  [dim]•[/dim] {folder.relative_to(target)}")

            console.print()

            confirmation = console.input(
                "[bold yellow]Proceed with cleanup? [y/N]: [/bold yellow]").strip().lower()

            if confirmation not in {"y", "yes"}:

                cleanup_cancelled = True

                console.print("[yellow]Python cache cleanup cancelled.[/yellow]")

            else:

                removed, failed, cleanup_elapsed = cleanup(paths)

                cache_removed = removed

                OPERATION_RESULTS.append({
                    "operation" : "Python Cache Cleanup",
                    "status" : "SUCCESS" if failed == 0 else "FAILED",
                    "time" : cleanup_elapsed,
                })

                result = Table(
                    title = "CLEANUP REPORT",
                    box = box.ROUNDED,
                    border_style = "green",
                )

                result.add_column("Metric", style = "cyan")

                result.add_column(
                    "Result",
                    justify = "right",
                )

                result.add_row(
                    "Removed",
                    f"[green]{removed}[/green]",
                )

                result.add_row(
                    "Failed",
                    f"[red]{failed}[/red]",
                )

                result.add_row(
                    "Space Before Cleanup",
                    format_size(total_size),
                )

                result.add_row(
                    "Cleanup Duration",
                    f"{cleanup_elapsed:.4f}s",
                )

                console.print(result)

                if failed:

                    exit_code = 1

    except (OSError, ValueError) as error:

        console.print(f"\n[bold red]ERROR:[/bold red] {error}")

        exit_code = 1

    finally:

        if clean_ruff_cache() is False:

            exit_code = 1

    total_elapsed = perf_counter() - start

    show_final_report()

    if cleanup_cancelled:

        console.print(
            Panel(
                "[bold yellow]OPERATION CANCELLED[/bold yellow]\n"
                "[dim]Ruff operations completed; Python caches were retained.[/dim]",
                border_style = "yellow",
            ))

    elif exit_code == 0:

        console.print(
            Panel(
                "[bold green]ALL OPERATIONS COMPLETED[/bold green]\n"
                f"Python cache directories removed: {cache_removed}\n"
                f"Total execution time: {total_elapsed:.4f}s",
                border_style = "green",
            ))

    else:

        console.print(
            Panel(
                "[bold red]EXECUTION COMPLETED WITH ERRORS[/bold red]\n"
                f"Total execution time: {total_elapsed:.4f}s",
                border_style = "red",
            ))

    return exit_code


if __name__ == "__main__":

    sys.exit(main())
