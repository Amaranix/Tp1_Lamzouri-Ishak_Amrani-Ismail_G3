"""Promotion : un modèle au-dessus du seuil reçoit l'alias champion, un modèle en dessous est refusé."""

import mlflow
import pytest
import yaml
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException
from promote import promouvoir

from train import main as entrainer_projet


def _params_avec_seuil(projet, seuil):
    chemin = projet / "params.yaml"
    params = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    params["promote"]["min_f1"] = seuil
    chemin.write_text(yaml.safe_dump(params), encoding="utf-8")
    return chemin


@pytest.fixture
def run_entraine(projet_temporaire, uri_mlflow):
    f1, run_id = entrainer_projet(racine=projet_temporaire, uri_suivi=uri_mlflow)
    return {"f1": f1, "run_id": run_id, "uri": uri_mlflow, "projet": projet_temporaire}


def test_promotion_acceptee_pose_l_alias_champion(run_entraine):
    chemin = _params_avec_seuil(run_entraine["projet"], seuil=0.0)
    resultat = promouvoir(run_entraine["uri"], chemin)

    assert resultat["promu"] is True
    mlflow.set_tracking_uri(run_entraine["uri"])
    alias = MlflowClient().get_model_version_by_alias("sentiment", "champion")
    assert str(alias.version) == str(resultat["version"])
    assert alias.run_id == run_entraine["run_id"]


def test_promotion_refusee_sous_le_seuil(run_entraine):
    chemin = _params_avec_seuil(run_entraine["projet"], seuil=1.01)
    resultat = promouvoir(run_entraine["uri"], chemin)

    assert resultat["promu"] is False
    assert "version" not in resultat
    mlflow.set_tracking_uri(run_entraine["uri"])
    # le modèle n'existe pas dans le registre : MLflow lève sa propre exception, pas une autre erreur
    with pytest.raises(MlflowException):
        MlflowClient().get_model_version_by_alias("sentiment", "champion")
