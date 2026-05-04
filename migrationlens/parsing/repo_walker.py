from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

from migrationlens.config import IGNORED_DIRS

SUPPORTED_CODE_SUFFIXES = {".py", ".java", ".js", ".ts", ".tsx", ".cs"}


def find_python_files(code_path: str | Path) -> List[Path]:
    root = Path(code_path)
    if root.is_file() and root.suffix == ".py":
        return [root]
    files: List[Path] = []
    for path in root.rglob("*.py"):
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        files.append(path)
    return sorted(files)


def iter_python_files(code_path: str | Path) -> Iterable[Path]:
    yield from find_python_files(code_path)


def find_code_files(code_path: str | Path) -> List[Path]:
    root = Path(code_path)
    if root.is_file() and root.suffix.lower() in SUPPORTED_CODE_SUFFIXES:
        return [root]
    files: List[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in SUPPORTED_CODE_SUFFIXES:
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        files.append(path)
    return sorted(files)
