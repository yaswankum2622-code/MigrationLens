from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import List, Optional

from migrationlens.models import Touchpoint
from migrationlens.parsing.tree_sitter_queries import CstNodeSpan, collect_relevant_cst_spans
from migrationlens.parsing.sql_parser import parse_sql

SQLISH = re.compile(
    r"\b(SELECT|INSERT|UPDATE|DELETE|CALL|WITH|CREATE|ALTER|DROP)\b|JSON_EXTRACT|GROUP_CONCAT|LIMIT\s+\d+\s*,",
    re.IGNORECASE,
)
MYSQL_URL = re.compile(r"mysql(?:\+pymysql)?://", re.IGNORECASE)


class ParserBackendUnavailable(RuntimeError):
    """Raised when a requested parser backend cannot be loaded."""


def parse_python_file(path: str | Path, backend: str = "auto") -> List[Touchpoint]:
    if backend == "ast":
        return AstCodeParser().parse(path)
    if backend == "tree_sitter":
        return TreeSitterCodeParser().parse(path)
    if backend == "auto":
        try:
            return TreeSitterCodeParser().parse(path)
        except Exception:
            return AstCodeParser(parser_fallback_used=True).parse(path)
    raise ValueError(f"Unknown parser backend: {backend}. Expected one of: auto, ast, tree_sitter")


class AstCodeParser:
    def __init__(self, parser_fallback_used: bool = False) -> None:
        self.parser_fallback_used = parser_fallback_used

    def parse(self, path: str | Path) -> List[Touchpoint]:
        source_path = Path(path)
        text = source_path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(text, filename=str(source_path))
        except SyntaxError as exc:
            return [
                Touchpoint(
                    file_path=str(source_path),
                    line_number=exc.lineno or 1,
                    function_name=None,
                    touchpoint_type="parse_error",
                    source_text=exc.msg,
                    confidence=0.2,
                    metadata={
                        "parser_backend": "ast",
                        "parser_fallback_used": self.parser_fallback_used,
                    },
                )
            ]

        visitor = DatabaseTouchpointVisitor(
            source_path,
            text,
            parser_backend="ast",
            parser_fallback_used=self.parser_fallback_used,
        )
        visitor.visit(tree)
        return visitor.touchpoints


class TreeSitterCodeParser:
    def parse(self, path: str | Path) -> List[Touchpoint]:
        source_path = Path(path)
        text = source_path.read_text(encoding="utf-8")
        tree = self._parse_with_tree_sitter(text)
        cst_spans = collect_relevant_cst_spans(tree, text)
        touchpoints = AstCodeParser(parser_fallback_used=False).parse(path)
        for touchpoint in touchpoints:
            touchpoint.metadata["parser_backend"] = "tree_sitter"
            touchpoint.metadata["parser_fallback_used"] = False
            touchpoint.metadata["cst_extraction_enabled"] = True
            touchpoint.metadata["cst_nodes_seen"] = len(cst_spans)
            span = _nearest_span(touchpoint.line_number, cst_spans)
            if span:
                touchpoint.metadata["cst_node_type"] = span.node_type
                touchpoint.metadata["start_line"] = span.start_line
                touchpoint.metadata["end_line"] = span.end_line
        return touchpoints

    def _parse_with_tree_sitter(self, source: str):
        try:
            from tree_sitter import Language, Parser
            import tree_sitter_python
        except Exception as exc:
            raise ParserBackendUnavailable("tree-sitter Python backend is not installed.") from exc

        try:
            language_factory = getattr(tree_sitter_python, "language")
            language = Language(language_factory())
            parser = Parser(language)
        except TypeError:
            language = tree_sitter_python.language()
            parser = Parser()
            if hasattr(parser, "set_language"):
                parser.set_language(language)
            else:
                parser.language = language
        except Exception as exc:
            raise ParserBackendUnavailable(f"tree-sitter Python backend could not be initialized: {exc}") from exc

        try:
            tree = parser.parse(source.encode("utf-8"))
        except Exception as exc:
            raise ParserBackendUnavailable(f"tree-sitter parse failed: {exc}") from exc
        if tree is None or getattr(tree.root_node, "has_error", False):
            raise ParserBackendUnavailable("tree-sitter parse produced syntax errors.")
        return tree


class DatabaseTouchpointVisitor(ast.NodeVisitor):
    def __init__(self, path: Path, source: str, parser_backend: str, parser_fallback_used: bool) -> None:
        self.path = path
        self.source = source
        self.lines = source.splitlines()
        self.function_stack: List[str] = []
        self.touchpoints: List[Touchpoint] = []
        self.parser_backend = parser_backend
        self.parser_fallback_used = parser_fallback_used

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.function_stack.append(node.name)
        self.generic_visit(node)
        self.function_stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.visit_FunctionDef(node)  # type: ignore[arg-type]

    def visit_Assign(self, node: ast.Assign) -> None:
        value_text = self.extract_text(node.value)
        target_names = [self.target_name(target) for target in node.targets]
        if value_text and any(name in {"query", "sql", "stmt"} for name in target_names):
            if SQLISH.search(value_text) or MYSQL_URL.search(value_text):
                self.add_touchpoint(node, "sql_assignment", value_text, confidence=0.9)
        if value_text and MYSQL_URL.search(value_text):
            self.add_touchpoint(node, "connection_url", value_text, confidence=0.95)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        value_text = self.extract_text(node.value) if node.value else None
        target = self.target_name(node.target)
        if value_text and target in {"query", "sql", "stmt"} and SQLISH.search(value_text):
            self.add_touchpoint(node, "sql_assignment", value_text, confidence=0.9)
        if value_text and MYSQL_URL.search(value_text):
            self.add_touchpoint(node, "connection_url", value_text, confidence=0.95)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        func_name = self.call_name(node.func)
        if func_name.endswith(".execute") or func_name == "execute":
            arg_text = self.extract_text(node.args[0]) if node.args else self.node_source(node)
            if arg_text and SQLISH.search(arg_text):
                self.add_touchpoint(node, "execute_call", arg_text, confidence=0.95)
        elif func_name in {"text", "sqlalchemy.text"}:
            arg_text = self.extract_text(node.args[0]) if node.args else self.node_source(node)
            if arg_text:
                self.add_touchpoint(node, "sqlalchemy_text", arg_text, confidence=0.95)
        elif func_name.endswith("func.group_concat") or func_name == "func.group_concat":
            self.add_touchpoint(node, "orm_call", self.node_source(node), confidence=0.95)
        elif func_name == "create_engine":
            arg_text = self.extract_text(node.args[0]) if node.args else ""
            if arg_text and MYSQL_URL.search(arg_text):
                self.add_touchpoint(node, "connection_url", arg_text, confidence=0.95)

        for keyword in node.keywords:
            if keyword.arg in {"mysql_charset", "mysql_engine"}:
                self.add_touchpoint(
                    keyword.value,
                    "table_option",
                    f"{keyword.arg}={self.extract_text(keyword.value) or self.node_source(keyword.value)}",
                    confidence=0.95,
                    metadata={"option": keyword.arg},
                )
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module and node.module.startswith("sqlalchemy.dialects.mysql"):
            self.add_touchpoint(node, "import_statement", self.node_source(node), confidence=0.95)
        self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str) and MYSQL_URL.search(node.value):
            self.add_touchpoint(node, "connection_url", node.value, confidence=0.9)

    def add_touchpoint(
        self,
        node: ast.AST,
        touchpoint_type: str,
        source_text: str,
        confidence: float,
        metadata: Optional[dict] = None,
    ) -> None:
        metadata = dict(metadata or {})
        metadata["parser_backend"] = self.parser_backend
        metadata["parser_fallback_used"] = self.parser_fallback_used
        metadata["node_type"] = node.__class__.__name__
        if SQLISH.search(source_text):
            metadata.update(parse_sql(source_text))
        line_number = getattr(node, "lineno", 1) or 1
        if line_number < 1:
            line_number = 1
        metadata["start_line"] = line_number
        metadata["end_line"] = getattr(node, "end_lineno", line_number) or line_number
        adjusted_confidence = confidence if getattr(node, "lineno", None) else min(confidence, 0.5)
        self.touchpoints.append(
            Touchpoint(
                file_path=str(self.path),
                line_number=line_number,
                function_name=self.function_stack[-1] if self.function_stack else None,
                touchpoint_type=touchpoint_type,
                source_text=source_text,
                context=self.node_source(node),
                confidence=adjusted_confidence,
                metadata=metadata,
            )
        )

    def extract_text(self, node: Optional[ast.AST]) -> Optional[str]:
        if node is None:
            return None
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.JoinedStr):
            parts: List[str] = []
            for value in node.values:
                if isinstance(value, ast.Constant):
                    parts.append(str(value.value))
                else:
                    parts.append("{expr}")
            return "".join(parts)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left = self.extract_text(node.left) or ""
            right = self.extract_text(node.right) or ""
            return left + right if left or right else None
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
            return self.extract_text(node.left)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
            return self.extract_text(node.func.value)
        return None

    def call_name(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            prefix = self.call_name(node.value)
            return f"{prefix}.{node.attr}" if prefix else node.attr
        return ""

    def target_name(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return node.attr
        return ""

    def node_source(self, node: ast.AST) -> str:
        return ast.get_source_segment(self.source, node) or self.line_for(node)

    def line_for(self, node: ast.AST) -> str:
        line_no = getattr(node, "lineno", 1)
        if 1 <= line_no <= len(self.lines):
            return self.lines[line_no - 1].strip()
        return ""


def _nearest_span(line_number: int, spans: list[CstNodeSpan]) -> CstNodeSpan | None:
    if not spans:
        return None
    containing = [span for span in spans if span.start_line <= line_number <= span.end_line]
    if containing:
        return min(containing, key=lambda span: (span.end_line - span.start_line, len(span.text)))
    return min(spans, key=lambda span: abs(span.start_line - line_number))
