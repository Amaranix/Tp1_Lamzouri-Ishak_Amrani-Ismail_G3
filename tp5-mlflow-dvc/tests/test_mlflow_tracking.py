"""Suivi MLflow : un entraînement doit produire un run complet dans l'experiment `sentiment-app`."""

import mlflow
from mlflow import MlflowClient

from train import EXPERIENCE, main


def test_run_contient_parametres_metrique_et_artefacts(projet_temporaire, uri_mlflow, params_du_projet):
    f1, run_id = main(racine=projet_temporaire, uri_suivi=uri_mlflow)

    mlflow.set_tracking_uri(uri_mlflow)
    client = MlflowClient()
    run = client.get_run(run_id)

    assert run.info.status == "FINISHED"
    # La valeur attendue vient de params.yaml : une expérience DVC peut la modifier.
    assert run.data.params["ngram_range"] == f"1-{params_du_projet['train']['ngram_max']}"
    assert run.data.params["min_df"] == "2"
    assert run.data.params["seed"] == "42"
    assert abs(run.data.metrics["f1_macro"] - f1) < 1e-9

    # Les fichiers du run : metrics.json (artefact du run).
    artefacts = {a.path for a in client.list_artifacts(run_id)}
    assert "metrics.json" in artefacts
    # Le modèle est un modèle journalisé (MLflow 3) : on vérifie qu'il se recharge depuis le run.
    modele = mlflow.sklearn.load_model(f"runs:/{run_id}/model")
    assert hasattr(modele, "predict")


def test_les_runs_sont_regroupes_dans_l_experiment(projet_temporaire, uri_mlflow):
    main(racine=projet_temporaire, uri_suivi=uri_mlflow)
    mlflow.set_tracking_uri(uri_mlflow)
    experience = MlflowClient().get_experiment_by_name(EXPERIENCE)
    assert experience is not None
    assert len(MlflowClient().search_runs([experience.experiment_id])) >= 1


def test_option_ngram_max_remplace_params_et_se_journalise(projet_temporaire, uri_mlflow):
    f1, run_id = main(racine=projet_temporaire, uri_suivi=uri_mlflow, ngram_max=3)
    mlflow.set_tracking_uri(uri_mlflow)
    run = MlflowClient().get_run(run_id)
    assert run.data.params["ngram_range"] == "1-3"
    assert abs(run.data.metrics["f1_macro"] - f1) < 1e-9
