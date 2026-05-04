from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CstNodeSpan:
    node_type: str
    start_line: int
    end_line: int
    text: str


def collect_relevant_cst_spans(tree, source: str) -> list[CstNodeSpan]:
    encoded = source.encode("utf-8")
    spans: list[CstNodeSpan] = []
    interesting = {
        "string",
        "concatenated_string",
        "string_content",
        "call",
        "assignment",
        "import_from_statement",
        "keyword_argument",
        "interpolation",
    }

    def visit(node) -> None:
        node_type = getattr(node, "type", "")
        if node_type in interesting:
            snippet = encoded[node.start_byte : node.end_byte].decode("utf-8", errors="ignore")
            if _looks_relevant(snippet):
                spans.append(
                    CstNodeSpan(
                        node_type=node_type,
                        start_line=int(node.start_point[0]) + 1,
                        end_line=int(node.end_point[0]) + 1,
                        text=snippet,
                    )
                )
        for child in getattr(node, "children", []) or []:
            visit(child)

    visit(tree.root_node)
    return spans


def _looks_relevant(text: str) -> bool:
    lowered = text.lower()
    return any(
        token in lowered
        for token in (
            "select",
            "insert",
            "update",
            "delete",
            "call",
            "json_extract",
            "group_concat",
            "mysql",
            "execute",
            "func.group_concat",
            "mysql_charset",
            "mysql_engine",
        )
    )
