"""Settings read from the environment (and from .env, if present)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    documents_dir: Path
    tickets_db: Path
    embeddings: str


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    return Settings(
        documents_dir=Path(os.getenv("DESK_DOCUMENTS", ROOT / "documents")),
        tickets_db=Path(os.getenv("DESK_TICKETS_DB", ROOT / "db" / "tickets.db")),
        embeddings=os.getenv("DESK_EMBEDDINGS", "minilm"),
    )
