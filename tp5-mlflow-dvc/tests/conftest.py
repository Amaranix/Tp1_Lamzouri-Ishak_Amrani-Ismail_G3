"""Configuration commune des tests : accès aux modules de src/ et jeux de données temporaires."""

import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from make_demo import generer  # noqa: E402
from prepare import preparer  # noqa: E402


@pytest.fixture
def projet_temporaire(tmp_path):
    """Copie minimale du projet dans un dossier temporaire : données préparées, params, models/."""
    (tmp_path / "params.yaml").write_text((RACINE / "params.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    # Même jeu que le projet réel (290 avis), pour que les tests portent sur le vrai modèle.
    train, test = preparer(generer(), seed=42, test_size=0.25)
    prepare = tmp_path / "data" / "prepared"
    prepare.mkdir(parents=True)
    train.to_csv(prepare / "train.csv", index=False)
    test.to_csv(prepare / "test.csv", index=False)
    return tmp_path


@pytest.fixture
def params_du_projet():
    return yaml.safe_load((RACINE / "params.yaml").read_text(encoding="utf-8"))


@pytest.fixture
def uri_mlflow(tmp_path):
    """Base MLflow isolée pour chaque test, pour ne pas polluer le dépôt."""
    return f"sqlite:///{tmp_path / 'mlflow.db'}"
