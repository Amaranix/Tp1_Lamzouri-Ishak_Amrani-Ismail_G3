import os
from pathlib import Path

import pytest

# avant toute fixture de session : un .env local avec RAG_ENABLED=1 ne doit pas charger le RAG
os.environ["RAG_ENABLED"] = "0"

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def cadrage_dir(root: Path) -> Path:
    return root / "docs" / "cadrage"
