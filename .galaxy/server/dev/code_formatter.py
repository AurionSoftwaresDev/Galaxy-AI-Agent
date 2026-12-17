'''
@ File        : code_formatter.py
@ Author      : Aurion
@ Helper      : AI(Claude/ChatGPT)
@ Description : A custom Python code formatter designed to maintain
                consistent, readable, and structured code formatting
                across Python projects.

@ Built With  : YAPF, LibCST, Rich
@ Inspiration : Inspired by own code formatters limitations Python formatting tools and the
                flexibility of custom formatting conventions.

@ Purpose     : To go beyond standard formatting by introducing
                personalized spacing rules, consistent indentation,
                and improved structural readability.

@ Features    : Recursive file discovery, directory exclusions,
                custom formatting rules, check-only mode, execution
                statistics, and terminal-based result reporting.

@ Philosophy  : Clean code is not just about syntax; it is also about
                consistency, readability, maintainability and fully customizable.
'''

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from time import perf_counter

import libcst as cst
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from yapf.yapflib.yapf_api import FormatCode

console : Console = Console()

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".idea",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "build",
    "dist",
}

class CustomStyle(cst.CSTTransformer):
    """Apply custom formatting rules to Python CST nodes."""

    def leave_Annotation(
        self,
        original_node: cst.Annotation,
        updated_node: cst.Annotation,
    ) -> cst.Annotation:
        """Normalize whitespace around type annotations."""

        return updated_node.with_changes(
            whitespace_before_indicator = cst.SimpleWhitespace(" "),
            whitespace_after_indicator = cst.SimpleWhitespace(" "),
        )

    def leave_DictElement(
        self,
        original_node: cst.DictElement,
        updated_node: cst.DictElement,
    ) -> cst.DictElement:
        """Normalize whitespace around dictionary colons."""

        return updated_node.with_changes(
            whitespace_before_colon = cst.SimpleWhitespace(" "),
            whitespace_after_colon = cst.SimpleWhitespace(" "),
        )

    def leave_Arg(
        self,
        original_node: cst.Arg,
        updated_node: cst.Arg,
    ) -> cst.Arg:
        """Normalize whitespace around keyword argument assignments."""

        if updated_node.keyword is not None:

            return updated_node.with_changes(
                equal = cst.AssignEqual(
                    whitespace_before = cst.SimpleWhitespace(" "),
                    whitespace_after = cst.SimpleWhitespace(" "),
                )
            )

        return updated_node

    def leave_IndentedBlock(
        self,
        original_node: cst.IndentedBlock,
        updated_node: cst.IndentedBlock,
    ) -> cst.IndentedBlock:
        """Insert blank lines before statements inside indented blocks."""

        body = list(updated_node.body)

        if not body:
            return updated_node

        for index, statement in enumerate(body):

            leading_lines = list(statement.leading_lines)

            if not leading_lines or leading_lines[0].comment is not None:
                leading_lines.insert(0, cst.EmptyLine())

            body[index] = statement.with_changes(
                leading_lines = tuple(leading_lines)
            )

        return updated_node.with_changes(
            body = tuple(body)
        )

        
    def add_blank_line(self, node):
        """Ensure one blank line before a control-flow clause."""

        leading_lines = node.leading_lines

        if (
            leading_lines
            and leading_lines[0].comment is None
            and not leading_lines[0].whitespace.value
        ):
            return node

        return node.with_changes(
            leading_lines=(cst.EmptyLine(), *leading_lines)
        )


    def leave_If(
        self,
        original_node: cst.If,
        updated_node: cst.If,
    ) -> cst.If:
        """Add spacing before else and elif clauses."""

        if isinstance(updated_node.orelse, (cst.Else, cst.If)):
            updated_node = updated_node.with_changes(
                orelse=self.add_blank_line(updated_node.orelse)
            )

        return updated_node


    def leave_Try(
        self,
        original_node: cst.Try,
        updated_node: cst.Try,
    ) -> cst.Try:
        """Add spacing before except, else and finally clauses."""

        updated_handlers = tuple(
            self.add_blank_line(handler)
            for handler in updated_node.handlers
        )

        updated_node = updated_node.with_changes(
            handlers=updated_handlers
        )

        if updated_node.orelse is not None:
            updated_node = updated_node.with_changes(
                orelse=self.add_blank_line(updated_node.orelse)
            )

        if updated_node.finalbody is not None:
            updated_node = updated_node.with_changes(
                finalbody=self.add_blank_line(updated_node.finalbody)
            )

        return updated_node
    
    def leave_ExceptHandler(
        self,
        original_node: cst.ExceptHandler,
        updated_node: cst.ExceptHandler,
    ) -> cst.ExceptHandler:
        """Preserve exception handler formatting."""

        return updated_node.with_changes(
            leading_lines = (cst.EmptyLine(),)
        )
                
def format_python(source: str) -> str:

    formatted, _ = FormatCode(
        source,
        style_config = {
            "based_on_style": "pep8",
            "INDENT_WIDTH": 4,
            "COLUMN_LIMIT": 100,
            "SPLIT_ALL_COMMA_SEPARATED_VALUES": True,
            "DEDENT_CLOSING_BRACKETS": True,
            "ALLOW_SPLIT_BEFORE_DEFAULT_OR_NAMED_ASSIGNS": True,
        }
    )

    module = cst.parse_module(formatted)

    return module.visit(CustomStyle()).code

def collect_files(paths : list[Path]) -> list[Path]:

    files = {}

    for path in paths:

        if not path.exists():

            console.print(f"[red]Path not found:[/red] {path}")
            continue

        if path.is_file():

            if path.suffix == ".py":

                files[path.resolve()] = path

            continue

        if path.is_dir():

            for file in path.rglob("*.py"):

                if any(part in EXCLUDED_DIRS for part in file.parts):

                    continue

                files[file.resolve()] = file

    return sorted(files.values())


def format_file(path : Path, check : bool = False) -> dict:

    start = perf_counter()

    try:

        source = path.read_text(encoding = "utf-8")

        formatted = format_python(source)

        changed = source != formatted

        if changed and not check:

            path.write_text(
                formatted,
                encoding = "utf-8",
                newline = "",
            )

        status = ("CHANGED" if changed else "UNCHANGED")

        if check and changed:

            status = "NEEDS FORMAT"

        return {
            "file" : str(path),
            "status" : status,
            "changed" : changed,
            "success" : True,
            "time" : perf_counter() - start,
        }

    except Exception as error:

        console.print(
            f"\n[bold red]FORMAT ERROR:[/bold red] {path}"
        )

        console.print_exception(
            show_locals = False
        )

        return {
            "file": str(path),
            "status": "FAILED",
            "changed": False,
            "success": False,
            "time": perf_counter() - start,
            "error": str(error),
        }
        
def display_results(results : list[dict], total_time : float):

    table = Table(
        title = "PYFORMAT RESULTS",
        box = box.ROUNDED,
        border_style = "blue",
    )

    table.add_column("File", style = "cyan")
    table.add_column("Status")
    table.add_column("Time", justify = "right")

    for result in results:

        status = result["status"]

        color = {
            "CHANGED" : "green",
            "UNCHANGED" : "yellow",
            "NEEDS FORMAT" : "yellow",
            "FAILED" : "red",
        }[status]

        table.add_row(
            result["file"],
            f"[{color}]{status}[/{color}]",
            f'{result["time"]:.6f}s',
        )

    console.print(table)

    successful = sum(r["success"] for r in results)
    failed = len(results) - successful
    changed = sum(r["changed"] for r in results)

    summary = (f"[green]Successful:[/green] {successful}\n"
               f"[yellow]Changed:[/yellow] {changed}\n"
               f"[red]Failed:[/red] {failed}\n"
               f"[bold cyan]Total time:[/bold cyan] "
               f"{total_time:.6f}s")

    console.print(
        Panel(
            summary,
            title = "Execution Summary",
            border_style = "green" if failed == 0 else "red",
        ))


def main():

    parser = argparse.ArgumentParser(
        prog = "pyformat",
        description = "Custom Python Code Formatter",
    )

    parser.add_argument(
        "paths",
        nargs = "+",
        type = Path,
        help = "Python files or directories to format",
    )

    parser.add_argument(
        "--check",
        action = "store_true",
        help = "Check formatting without modifying files",
    )

    args = parser.parse_args()

    start = perf_counter()

    files = collect_files(args.paths)

    if not files:

        console.print("[yellow]No Python files found.[/yellow]")
        return 1

    console.print(
        Panel(
            f"[bold cyan]PYFORMAT[/bold cyan]\n"
            f"Files discovered: {len(files)}\n"
            f"Mode: {'CHECK' if args.check else 'FORMAT'}",
            border_style = "blue",
        ))

    results = []

    for path in files:

        results.append(format_file(path, check = args.check))

    total_time = perf_counter() - start

    display_results(results, total_time)

    if any(not r["success"] for r in results):

        return 1

    if args.check and any(r["changed"] for r in results):

        return 1

    return 0


if __name__ == "__main__":

    sys.exit(main())
