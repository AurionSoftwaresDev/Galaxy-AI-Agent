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
INDENT = "    "


class CustomStyle(cst.CSTTransformer):
    
    """Apply custom formatting rules to Python CST nodes."""

    def __init__(
        self,
    ) -> None:

        super().__init__()

        self.depth = 0

        self.block = 0

        self.annotation = 0

        self.fstring = 0

        self.direct_tuples = {}

    # ------------------------------------------------------------------
    # Context tracking
    # ------------------------------------------------------------------

    def visit_Annotation(
        self,
        node : cst.Annotation,
    ) -> None:

        self.annotation += 1

    def visit_FormattedString(
        self,
        node : cst.FormattedString,
    ) -> None:

        self.fstring += 1

    def leave_FormattedString(
        self,
        original_node : cst.FormattedString,
        updated_node : cst.FormattedString,
    ) -> cst.FormattedString:

        self.fstring -= 1

        return updated_node

        # ------------------------------------------------------------------

    # Parenthesized ternary expressions
    # ------------------------------------------------------------------

    def _ifexp_ok(
        self,
        node : cst.IfExp,
    ) -> bool:

        return self.fstring == 0 and self.annotation == 0 and bool(
            node.lpar,
        )

    def visit_IfExp(
        self,
        node : cst.IfExp,
    ) -> None:

        if self._ifexp_ok(
            node,
        ):

            self.depth += 1

    def leave_IfExp(
        self,
        original_node : cst.IfExp,
        updated_node : cst.IfExp,
    ) -> cst.IfExp:

        if not self._ifexp_ok(
            original_node,
        ):

            return updated_node

        self.depth -= 1

        level = self.depth

        lpar = list(
            updated_node.lpar,
        )

        rpar = list(
            updated_node.rpar,
        )

        lpar[0] = lpar[0].with_changes(
            whitespace_after = self._ws(
                level + 1,
            ),
        )

        rpar[-1] = rpar[-1].with_changes(
            whitespace_before = self._ws(
                level,
            ),
        )

        return updated_node.with_changes(
            whitespace_before_if = self._ws(
                level + 1,
            ),
            whitespace_after_if = cst.SimpleWhitespace(
                " ",
            ),
            whitespace_before_else = cst.SimpleWhitespace(
                " ",
            ),
            whitespace_after_else = cst.SimpleWhitespace(
                " ",
            ),
            lpar = tuple(
                lpar,
            ),
            rpar = tuple(
                rpar,
            ),
        )

    # ------------------0-----------------------------------------------
    # Parenthesized and/or expressions
    # ------------------------------------------------------------------

    def _bool_ok(
        self,
        node : cst.BooleanOperation,
    ) -> bool:

        return self.fstring == 0 and self.annotation == 0 and bool(
            node.lpar,
        )

    def _break_operators(
        self,
        node : cst.BooleanOperation,
        level : int,
    ) -> cst.BooleanOperation:
        
        """a and b and c -> operator at end of line, every operand on its own line."""

        left = node.left

        if isinstance(
            left,
            cst.BooleanOperation,
        ) and not left.lpar:

            left = self._break_operators(
                left,
                level,
            )

        operator = node.operator.with_changes(
            whitespace_before = cst.SimpleWhitespace(
                " ",
            ),
            whitespace_after = self._ws(
                level + 1,
            ),
        )

        return node.with_changes(
            left = left,
            operator = operator,
        )

    def visit_BooleanOperation(
        self,
        node : cst.BooleanOperation,
    ) -> None:

        if self._bool_ok(
            node,
        ):

            self.depth += 1

    def leave_IndentedBlock(
        self,
        original_node : cst.IndentedBlock,
        updated_node : cst.IndentedBlock,
    ) -> cst.IndentedBlock:
        
        """Insert blank lines before statements inside indented blocks."""

        self.block -= 1

        body = list(
            updated_node.body,
        )

        if not body:

            return updated_node

        for index, statement in enumerate(
            body,
        ):

            leading_lines = list(
                statement.leading_lines,
            )

            if not leading_lines or leading_lines[0].comment is not None:

                leading_lines.insert(
                    0,
                    cst.EmptyLine(),
                )

            body[index] = statement.with_changes(
                leading_lines = tuple(
                    leading_lines,
                ),
            )

        return updated_node.with_changes(
            body = tuple(
                body,
            ),
        )

    def add_blank_line(
        self,
        node,
    ):
        
        """Ensure one blank line before a control-flow clause."""

        leading_lines = node.leading_lines

        if (
            leading_lines and
            leading_lines[0].comment is None and
            not leading_lines[0].whitespace.value
        ):

            return node

        return node.with_changes(
            leading_lines = (
                cst.EmptyLine(),
                *leading_lines
            ),
        )

    def leave_If(
        self,
        original_node : cst.If,
        updated_node : cst.If,
    ) -> cst.If:
        
        """Add spacing before else and elif clauses."""

        if isinstance(
            updated_node.orelse,
            (cst.Else, cst.If),
        ):

            updated_node = updated_node.with_changes(
                orelse = self.add_blank_line(
                    updated_node.orelse,
                ),
            )

        return updated_node

    def leave_Try(
        self,
        original_node : cst.Try,
        updated_node : cst.Try,
    ) -> cst.Try:
        
        """Add spacing before except, else and finally clauses."""

        updated_node = updated_node.with_changes(
            handlers = tuple(
            self.add_blank_line(
                handler,
            ) for handler in updated_node.handlers),
        )

        if updated_node.orelse is not None:

            updated_node = updated_node.with_changes(
                orelse = self.add_blank_line(
                    updated_node.orelse,
                ),
            )

        if updated_node.finalbody is not None:

            updated_node = updated_node.with_changes(
                finalbody = self.add_blank_line(
                    updated_node.finalbody,
                ),
            )

        return updated_node

    def leave_BooleanOperation(
        self,
        original_node : cst.BooleanOperation,
        updated_node : cst.BooleanOperation,
    ) -> cst.BooleanOperation:

        if not self._bool_ok(
            original_node,
        ):

            return updated_node

        self.depth -= 1

        level = self.depth

        node = self._break_operators(
            updated_node,
            level,
        )

        lpar = list(
            node.lpar,
        )

        rpar = list(
            node.rpar,
        )

        lpar[0] = lpar[0].with_changes(
            whitespace_after = self._ws(
                level + 1,
            ),
        )

        rpar[-1] = rpar[-1].with_changes(
            whitespace_before = self._ws(
                level,
            ),
        )

        return node.with_changes(
            lpar = tuple(
                lpar,
            ),
            rpar = tuple(
                rpar,
            ),
        )

    # ------------------------------------------------------------------
    # Helpers for bracket exploding
    # ------------------------------------------------------------------

    def _ws(
        self,
        level : int,
        old = None,
    ) -> cst.ParenthesizedWhitespace:
        
        """Newline + indentation of `level`. indent=True already adds the block indent."""

        indent = INDENT * level

        first_line = cst.TrailingWhitespace()

        empty_lines = ()

        if isinstance(
            old,
            cst.ParenthesizedWhitespace,
        ):

            first_line = old.first_line

            empty_lines = tuple(
                cst.EmptyLine(
                indent = True,
                whitespace = cst.SimpleWhitespace(
                    indent,
                ),
                comment = line.comment,
            ) for line in old.empty_lines if line.comment is not None)

        return cst.ParenthesizedWhitespace(
            first_line = first_line,
            empty_lines = empty_lines,
            indent = True,
            last_line = cst.SimpleWhitespace(
                indent,
            ),
        )

    def _fix_item(
        self,
        item,
        index : int,
        total : int,
        level : int,
        trailing : bool = True,
    ):
        
        """Put every item on its own line; last item dedents to `level`."""

        old = item.comma.whitespace_after if isinstance(
            item.comma,
            cst.Comma,
        ) else None

        if old is None and index == total - 1:

            for attr in ("whitespace_after_arg", "whitespace_after_param"):

                value = getattr(
                    item,
                    attr,
                    None,
                )

                if isinstance(
                    value,
                    cst.ParenthesizedWhitespace,
                ):

                    old = value

        if index < total - 1:

            comma = cst.Comma(
                whitespace_before = cst.SimpleWhitespace(
                    "",
                ),
                whitespace_after = self._ws(
                    level + 1,
                    old,
                ),
            )

        elif trailing:

            comma = cst.Comma(
                whitespace_before = cst.SimpleWhitespace(
                    "",
                ),
                whitespace_after = self._ws(
                    level,
                    old,
                ),
            )

        else:

            comma = cst.MaybeSentinel.DEFAULT

        changes = {
            "comma" : comma,
        }

        for attr in ("whitespace_after_arg", "whitespace_after_param"):

            if hasattr(
                item,
                attr,
            ):

                changes[attr] = cst.SimpleWhitespace(
                    "",
                )

        return item.with_changes(
            **changes,
        )

    def _fix_items(
        self,
        items,
        level : int,
        trailing : bool = True,
    ) -> tuple:

        total = len(
            items,
        )

        return tuple(
            self._fix_item(
            item,
            index,
            total,
            level,
            trailing,
        ) for index, item in enumerate(
            items,
        ))

    @staticmethod
    def _param_items(
        params : cst.Parameters,
    ) -> list:

        items = list(
            params.posonly_params,
        )

        if isinstance(
            params.posonly_ind,
            cst.ParamSlash,
        ):

            items.append(
                params.posonly_ind,
            )

        items += list(
            params.params,
        )

        if isinstance(
            params.star_arg,
            (cst.Param, cst.ParamStar),
        ):

            items.append(
                params.star_arg,
            )

        items += list(
            params.kwonly_params,
        )

        if params.star_kwarg is not None:

            items.append(
                params.star_kwarg,
            )

        return items

    # ------------------------------------------------------------------
    # "Should this node be exploded?" rules
    # ------------------------------------------------------------------

    def _call_ok(
        self,
        node : cst.Call,
    ) -> bool:

        return (
            self.fstring == 0 and
            bool(
                node.args,
            ) and
            not any(isinstance(
                arg.value,
                cst.GeneratorExp,
            ) for arg in node.args)
        )

    def _collection_ok(
        self,
        node,
    ) -> bool:

        return self.fstring == 0 and bool(
            node.elements,
        )

    def _list_ok(
        self,
        node : cst.List,
    ) -> bool:

        return self.fstring == 0 and self.annotation == 0 and bool(
            node.elements,
        )

    @staticmethod
    def _wide_subscript(
        node : cst.Subscript,
    ) -> bool:

        if len(
            node.slice,
        ) >= 2:
            
            return True

        if len(
            node.slice,
        ) == 1:

            inner = node.slice[0].slice

            if isinstance(
                inner,
                cst.Index,
            ) and isinstance(
                inner.value,
                cst.Subscript,
            ):
                
                return CustomStyle._wide_subscript(
                    inner.value,
                )

        return False

    def _subscript_ok(
        self,
        node : cst.Subscript,
    ) -> bool:

        return self.fstring == 0 and self.annotation > 0 and self._wide_subscript(
            node,
        )

    def _def_ok(
        self,
        node : cst.FunctionDef,
    ) -> bool:

        return self.fstring == 0 and bool(
            self._param_items(
                node.params,
            ),
        )

    # ------------------------------------------------------------------
    # Depth tracking (only inside the bracket part of each node)
    # ------------------------------------------------------------------

    def visit_Call_args(
        self,
        node : cst.Call,
    ) -> None:

        if self._call_ok(
            node,
        ):

            self.depth += 1

    def leave_Call_args(
        self,
        node : cst.Call,
    ) -> None:

        if self._call_ok(
            node,
        ):

            self.depth -= 1

    def visit_Dict_elements(
        self,
        node : cst.Dict,
    ) -> None:

        if self._collection_ok(
            node,
        ):

            self.depth += 1

    def leave_Dict_elements(
        self,
        node : cst.Dict,
    ) -> None:

        if self._collection_ok(
            node,
        ):

            self.depth -= 1

    def visit_Set_elements(
        self,
        node : cst.Set,
    ) -> None:

        if self._collection_ok(
            node,
        ):

            self.depth += 1

    def leave_Set_elements(
        self,
        node : cst.Set,
    ) -> None:

        if self._collection_ok(
            node,
        ):

            self.depth -= 1

    def visit_List_elements(
        self,
        node : cst.List,
    ) -> None:

        if self._list_ok(
            node,
        ):

            self.depth += 1

    def leave_List_elements(
        self,
        node : cst.List,
    ) -> None:

        if self._list_ok(
            node,
        ):

            self.depth -= 1

    def visit_Subscript_slice(
        self,
        node : cst.Subscript,
    ) -> None:

        if self._subscript_ok(
            node,
        ):

            self.depth += 1

    def leave_Subscript_slice(
        self,
        node : cst.Subscript,
    ) -> None:

        if self._subscript_ok(
            node,
        ):

            self.depth -= 1

    def visit_FunctionDef_params(
        self,
        node : cst.FunctionDef,
    ) -> None:

        if self._def_ok(
            node,
        ):

            self.depth += 1

    def leave_FunctionDef_params(
        self,
        node : cst.FunctionDef,
    ) -> None:

        if self._def_ok(
            node,
        ):

            self.depth -= 1

    # ------------------------------------------------------------------
    # Exploding
    # ------------------------------------------------------------------

    def leave_Call(
        self,
        original_node : cst.Call,
        updated_node : cst.Call,
    ) -> cst.Call:

        if not self._call_ok(
            original_node,
        ):

            return updated_node

        level = self.depth

        return updated_node.with_changes(
            whitespace_after_func = cst.SimpleWhitespace(
                "",
            ),
            whitespace_before_args = self._ws(
                level + 1,
                updated_node.whitespace_before_args,
            ),
            args = self._fix_items(
                updated_node.args,
                level,
            ),
        )

    def leave_Dict(
        self,
        original_node : cst.Dict,
        updated_node : cst.Dict,
    ) -> cst.Dict:

        if not self._collection_ok(
            original_node,
        ):

            return updated_node

        level = self.depth

        return updated_node.with_changes(
            lbrace = updated_node.lbrace.with_changes(
                whitespace_after = self._ws(
                    level + 1,
                    updated_node.lbrace.whitespace_after,
                ),
            ),
            rbrace = updated_node.rbrace.with_changes(
                whitespace_before = cst.SimpleWhitespace(
                    "",
                ),
            ),
            elements = self._fix_items(
                updated_node.elements,
                level,
            ),
        )

    def leave_Set(
        self,
        original_node : cst.Set,
        updated_node : cst.Set,
    ) -> cst.Set:

        if not self._collection_ok(
            original_node,
        ):

            return updated_node

        level = self.depth

        return updated_node.with_changes(
            lbrace = updated_node.lbrace.with_changes(
                whitespace_after = self._ws(
                    level + 1,
                    updated_node.lbrace.whitespace_after,
                ),
            ),
            rbrace = updated_node.rbrace.with_changes(
                whitespace_before = cst.SimpleWhitespace(
                    "",
                ),
            ),
            elements = self._fix_items(
                updated_node.elements,
                level,
            ),
        )

    def leave_List(
        self,
        original_node : cst.List,
        updated_node : cst.List,
    ) -> cst.List:

        if not self._list_ok(
            original_node,
        ):

            return updated_node

        level = self.depth

        return updated_node.with_changes(
            lbracket = updated_node.lbracket.with_changes(
                whitespace_after = self._ws(
                    level + 1,
                    updated_node.lbracket.whitespace_after,
                ),
            ),
            rbracket = updated_node.rbracket.with_changes(
                whitespace_before = cst.SimpleWhitespace(
                    "",
                ),
            ),
            elements = self._fix_items(
                updated_node.elements,
                level,
            ),
        )

    def leave_Subscript(
        self,
        original_node : cst.Subscript,
        updated_node : cst.Subscript,
    ) -> cst.Subscript:

        if not self._subscript_ok(
            original_node,
        ):

            return updated_node

        level = self.depth

        return updated_node.with_changes(
            whitespace_after_value = cst.SimpleWhitespace(
                "",
            ),
            lbracket = updated_node.lbracket.with_changes(
                whitespace_after = self._ws(
                    level + 1,
                    updated_node.lbracket.whitespace_after,
                ),
            ),
            rbracket = updated_node.rbracket.with_changes(
                whitespace_before = self._ws(
                    level,
                    updated_node.rbracket.whitespace_before,
                ),
            ),
            # trailing=False: `dict[str, object,]` would become a tuple
            slice = self._fix_items(
                updated_node.slice,
                level,
                trailing = False,
            ),
        )

    def leave_FunctionDef(
        self,
        original_node : cst.FunctionDef,
        updated_node : cst.FunctionDef,
    ) -> cst.FunctionDef:

        if not self._def_ok(
            original_node,
        ):

            return updated_node

        level = self.depth

        params = updated_node.params

        items = self._param_items(
            params,
        )

        total = len(
            items,
        )

        fixed = iter(
            self._fix_item(
            item,
            index,
            total,
            level,
        ) for index, item in enumerate(
            items,
        ))

        posonly_params = tuple(next(
            fixed,
        ) for _ in params.posonly_params)

        posonly_ind = next(
            fixed,
        ) if isinstance(
            params.posonly_ind,
            cst.ParamSlash,
        ) else params.posonly_ind

        normal_params = tuple(next(
            fixed,
        ) for _ in params.params)

        star_arg = next(
            fixed,
        ) if isinstance(
            params.star_arg,
            (cst.Param, cst.ParamStar),
        ) else params.star_arg

        kwonly_params = tuple(next(
            fixed,
        ) for _ in params.kwonly_params)

        star_kwarg = next(
            fixed,
        ) if params.star_kwarg is not None else None

        return updated_node.with_changes(
            whitespace_before_params = self._ws(
                level + 1,
                updated_node.whitespace_before_params,
            ),
            params = params.with_changes(
                posonly_params = posonly_params,
                posonly_ind = posonly_ind,
                params = normal_params,
                star_arg = star_arg,
                kwonly_params = kwonly_params,
                star_kwarg = star_kwarg,
            ),
        )

    # ------------------------------------------------------------------
    # Parenthesized tuples that sit directly inside a list / set / dict / tuple
    # ------------------------------------------------------------------

    def _register_tuples(
        self,
        values,
        trailing : bool = True,
    ) -> None:

        for value in values:

            if isinstance(
                value,
                cst.Tuple,
            ):
                
                self.direct_tuples[id(
                    value,
                )] = trailing

    def visit_Call(
        self,
        node : cst.Call,
    ) -> None:
        
        """Tuples passed as keyword arguments: explode, but no trailing comma."""

        self._register_tuples(
            (arg.value for arg in node.args if arg.keyword is not None),
            trailing = False,
        )

    def visit_List(
        self,
        node : cst.List,
    ) -> None:

        self._register_tuples(element.value for element in node.elements)

    def visit_Set(
        self,
        node : cst.Set,
    ) -> None:

        self._register_tuples(element.value for element in node.elements)

    def visit_Tuple(
        self,
        node : cst.Tuple,
    ) -> None:

        self._register_tuples(element.value for element in node.elements)

    def visit_Dict(
        self,
        node : cst.Dict,
    ) -> None:

        self._register_tuples(element.value for element in node.elements
                              if isinstance(
            element,
            cst.DictElement,
        ))

    def _tuple_ok(
        self,
        node : cst.Tuple,
    ) -> bool:

        return (
            self.fstring == 0 and
            self.annotation == 0 and
            bool(
                node.lpar,
            ) and
            len(
                node.elements,
            ) >= 2 and
            id(
                node,
            ) in self.direct_tuples
        )

    def visit_Tuple_elements(
        self,
        node : cst.Tuple,
    ) -> None:
        
        if self._tuple_ok(
            node,
        ):
            
            self.depth += 1

    def leave_Tuple_elements(
        self,
        node : cst.Tuple,
    ) -> None:
        
        if self._tuple_ok(
            node,
        ):
            
            self.depth -= 1

    def leave_Tuple(
        self,
        original_node : cst.Tuple,
        updated_node : cst.Tuple,
    ) -> cst.Tuple:

        if not self._tuple_ok(
            original_node,
        ):
            
            return updated_node

        level = self.depth
        
        trailing = self.direct_tuples[id(
            original_node,
        )]

        lpar = list(
            updated_node.lpar,
        )
        
        rpar = list(
            updated_node.rpar,
        )

        lpar[-1] = lpar[-1].with_changes(
            whitespace_after = self._ws(
                level + 1,
                lpar[-1].whitespace_after,
            ),
        )

        if trailing:
            
            # the last comma already carries the newline before ")"
            rpar[0] = rpar[0].with_changes(
                whitespace_before = cst.SimpleWhitespace(
                    "",
                ),
            )
        
        else:
            
            rpar[0] = rpar[0].with_changes(
                whitespace_before = self._ws(
                    level,
                ),
            )

        return updated_node.with_changes(
            lpar = tuple(
                lpar,
            ),
            rpar = tuple(
                rpar,
            ),
            elements = self._fix_items(
                updated_node.elements,
                level,
                trailing = trailing,
            ),
        )

    # ------------------------------------------------------------------
    # Existing rules
    # ------------------------------------------------------------------

    def leave_Annotation(
        self,
        original_node : cst.Annotation,
        updated_node : cst.Annotation,
    ) -> cst.Annotation:
        
        """Normalize whitespace around type annotations."""

        self.annotation -= 1

        return updated_node.with_changes(
            whitespace_before_indicator = cst.SimpleWhitespace(
                " ",
            ),
            whitespace_after_indicator = cst.SimpleWhitespace(
                " ",
            ),
        )

    def leave_Param(
        self,
        original_node : cst.Param,
        updated_node : cst.Param,
    ) -> cst.Param:
        
        """Normalize whitespace around default values."""

        if updated_node.default is not None:

            return updated_node.with_changes(
                equal = cst.AssignEqual(
                    whitespace_before = cst.SimpleWhitespace(
                        " ",
                    ),
                    whitespace_after = cst.SimpleWhitespace(
                        " ",
                    ),
                ),
            )

        return updated_node

    def leave_DictElement(
        self,
        original_node : cst.DictElement,
        updated_node : cst.DictElement,
    ) -> cst.DictElement:
        
        """Normalize whitespace around dictionary colons."""

        return updated_node.with_changes(
            whitespace_before_colon = cst.SimpleWhitespace(
                " ",
            ),
            whitespace_after_colon = cst.SimpleWhitespace(
                " ",
            ),
        )

    def leave_Arg(
        self,
        original_node : cst.Arg,
        updated_node : cst.Arg,
    ) -> cst.Arg:
        
        """Normalize whitespace around keyword argument assignments."""

        if updated_node.keyword is not None:

            return updated_node.with_changes(
                equal = cst.AssignEqual(
                    whitespace_before = cst.SimpleWhitespace(
                        " ",
                    ),
                    whitespace_after = cst.SimpleWhitespace(
                        " ",
                    ),
                ),
            )

        return updated_node

    def visit_IndentedBlock(
        self,
        node : cst.IndentedBlock,
    ) -> None:

        self.block += 1


def format_python(
    source : str,
) -> str:

    formatted, _ = FormatCode(
        source,
        style_config = {
            "based_on_style" : "pep8",
            "INDENT_WIDTH" : 4,
            "COLUMN_LIMIT" : 100,
        },
    )

    module = cst.parse_module(
        formatted,
    )

    return module.visit(
        CustomStyle(),
    ).code


def collect_files(
    paths : list[Path],
) -> list[Path]:

    files = {}

    for path in paths:

        if not path.exists():

            console.print(
                f"[red]Path not found:[/red] {path}",
            )

            continue

        if path.is_file():

            if path.suffix == ".py":

                files[path.resolve()] = path

            continue

        if path.is_dir():

            for file in path.rglob(
                "*.py",
            ):

                if any(part in EXCLUDED_DIRS for part in file.parts):

                    continue

                files[file.resolve()] = file

    return sorted(
        files.values(),
    )


def format_file(
    path : Path,
    check : bool = False,
) -> dict:

    start = perf_counter()

    try:

        source = path.read_text(
            encoding = "utf-8",
        )

        formatted = format_python(
            source,
        )

        changed = source != formatted

        if changed and not check:

            path.write_text(
                formatted,
                encoding = "utf-8",
                newline = "",
            )

        status = (
            "CHANGED"
            if changed else "UNCHANGED"
        )

        if check and changed:

            status = "NEEDS FORMAT"

        return {
            "file" : str(
                path,
            ),
            "status" : status,
            "changed" : changed,
            "success" : True,
            "time" : perf_counter() - start,
        }

    except Exception as error:

        console.print(
            f"\n[bold red]FORMAT ERROR:[/bold red] {path}",
        )

        console.print_exception(
            show_locals = False,
        )

        return {
            "file" : str(
                path,
            ),
            "status" : "FAILED",
            "changed" : False,
            "success" : False,
            "time" : perf_counter() - start,
            "error" : str(
                error,
            ),
        }


def display_results(
    results : list[dict],
    total_time : float,
):

    table = Table(
        title = "PYFORMAT RESULTS",
        box = box.ROUNDED,
        border_style = "blue",
    )

    table.add_column(
        "File",
        style = "cyan",
    )

    table.add_column(
        "Status",
    )

    table.add_column(
        "Time",
        justify = "right",
    )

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

    console.print(
        table,
    )

    successful = sum(r["success"] for r in results)

    failed = len(
        results,
    ) - successful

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
        ),
    )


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

    files = collect_files(
        args.paths,
    )

    if not files:

        console.print(
            "[yellow]No Python files found.[/yellow]",
        )

        return 1

    console.print(
        Panel(
            f"[bold cyan]PYFORMAT[/bold cyan]\n"
            f"Files discovered: {len(files)}\n"
            f"Mode: {'CHECK' if args.check else 'FORMAT'}",
            border_style = "blue",
        ),
    )

    results = []

    for path in files:

        results.append(
            format_file(
                path,
                check = args.check,
            ),
        )

    total_time = perf_counter() - start

    display_results(
        results,
        total_time,
    )

    if any(not r["success"] for r in results):

        return 1

    if args.check and any(r["changed"] for r in results):

        return 1

    return 0


if __name__ == "__main__":

    sys.exit(
        main(),
    )
