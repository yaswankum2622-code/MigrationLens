from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import List, Optional

from migrationlens.models import Touchpoint

SQLISH = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE|CALL|WITH)\b", re.IGNORECASE)


def trace_dynamic_sql(path: str | Path) -> List[Touchpoint]:
    source_path = Path(path)
    text = source_path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(text, filename=str(source_path))
    except SyntaxError:
        return []
    visitor = DynamicSqlVisitor(source_path, text)
    visitor.visit(tree)
    return visitor.touchpoints


class DynamicSqlVisitor(ast.NodeVisitor):
    def __init__(self, path: Path, source: str) -> None:
        self.path = path
        self.source = source
        self.function_stack: List[str] = []
        self.touchpoints: List[Touchpoint] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.function_stack.append(node.name)
        self.generic_visit(node)
        self.function_stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.visit_FunctionDef(node)  # type: ignore[arg-type]

    def visit_JoinedStr(self, node: ast.JoinedStr) -> None:
        text = ast.get_source_segment(self.source, node) or ""
        if SQLISH.search(text):
            self.add(node, text, "f-string SQL construction")
        self.generic_visit(node)

    def visit_BinOp(self, node: ast.BinOp) -> None:
        text = ast.get_source_segment(self.source, node) or ""
        if isinstance(node.op, ast.Add) and SQLISH.search(text):
            self.add(node, text, "string concatenated SQL")
        if isinstance(node.op, ast.Mod) and SQLISH.search(text):
            self.add(node, text, "percent-format SQL")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        text = ast.get_source_segment(self.source, node) or ""
        if isinstance(node.func, ast.Attribute) and node.func.attr == "format" and SQLISH.search(text):
            self.add(node, text, ".format SQL")
        self.generic_visit(node)

    def add(self, node: ast.AST, source_text: str, reason: str) -> None:
        line_number = getattr(node, "lineno", 1) or 1
        if line_number < 1:
            line_number = 1
        confidence = 0.8 if getattr(node, "lineno", None) else 0.5

        for existing in list(self.touchpoints):
            if existing.line_number != line_number or existing.metadata.get("dynamic_reason") != reason:
                continue
            if existing.source_text == source_text or existing.source_text in source_text:
                self.touchpoints.remove(existing)
                break
            if source_text in existing.source_text:
                return

        self.touchpoints.append(
            Touchpoint(
                file_path=str(self.path),
                line_number=line_number,
                function_name=self.function_stack[-1] if self.function_stack else None,
                touchpoint_type="dynamic_sql",
                source_text=source_text,
                context=source_text,
                confidence=confidence,
                metadata={
                    "dynamic_reason": reason,
                    "parser_backend": "ast",
                    "parser_fallback_used": False,
                    "node_type": node.__class__.__name__,
                    "start_line": line_number,
                    "end_line": getattr(node, "end_lineno", line_number) or line_number,
                },
            )
        )
