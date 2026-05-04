from __future__ import annotations

from pathlib import Path
from typing import Set

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    gemini_api_key: str = ""


ROOT_DIR = Path(__file__).resolve().parents[1]
RULE_CATALOG_DIR = ROOT_DIR / "migrationlens" / "rules" / "catalog"
DEFAULT_REPORT_DIR = ROOT_DIR / "reports"
IGNORED_DIRS: Set[str] = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
}
