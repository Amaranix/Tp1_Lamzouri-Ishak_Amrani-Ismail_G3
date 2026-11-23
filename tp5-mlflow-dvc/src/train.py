"""Étape `train` du pipeline : entraîne un classifieur TF-IDF + régression logistique.

Entrée  : data/prepared/train.csv et data/prepared/test.csv
Sorties : models/sentiment.joblib, models/metrics.json
Suivi   : un run MLflow dans l'experiment `sentiment-app`
Paramètres lus dans params.yaml, section `train` : seed, ngram_max, min_df.
L'option --ngram-max remplace ngram_max (utilisée par le projet MLflow, voir MLproject).
Si un run MLflow est déjà actif (cas de `mlflow run`), le script le réutilise.

Le score F1 macro est calculé sur le jeu de test. Il sert à mesurer, pas à choisir :
le choix du modèle se fait sur une validation distincte (voir README).
"""

import argparse
import json
import os
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
EXPERIENCE = "sentiment-app"


def construire_pipeline(ngram_max: int, min_df: int, seed: int) -> Pipeline:
    """Vectorisation TF-IDF suivie d'une régression logistique."""
    # sans cette garde, ngram_range=(1, 0) est accepté ici et ne casse qu'au fit(), loin de la cause
    if ngram_max < 1:
        raise ValueError(f"ngram_max doit être au moins 1 (reçu : {ngram_max})")
    return Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, ngram_max), min_df=min_df)),
            ("clf", LogisticRegression(max_iter=1000, random_state=seed)),
        ]
    )


def entrainer(train_df: pd.DataFrame, test_df: pd.DataFrame, ngram_max: int, min_df: int, seed: int):
    """Entraîne le pipeline et retourne (modèle, F1 macro sur le jeu de test)."""
    modele = construire_pipeline(ngram_max, min_df, seed)
    modele.fit(train_df["text"], train_df["label"])
    predictions = modele.predict(test_df["text"])
    f1 = f1_score(test_df["label"], predictions, average="macro")
    return modele, float(f1)


def main(racine: Path = ROOT, uri_suivi: str | None = None, ngram_max: int | None = None) -> tuple[float, str]:
    """Exécute l'étape complète. Retourne (F1 macro, identifiant du run MLflow)."""
    params = yaml.safe_load((racine / "params.yaml").read_text(encoding="utf-8"))["train"]
    if ngram_max is not None:
        params["ngram_max"] = ngram_max
    prepare = racine / "data" / "prepared"
    train_df = pd.read_csv(prepare / "train.csv")
    test_df = pd.read_csv(prepare / "test.csv")

    modele, f1 = entrainer(
        train_df, test_df, params["ngram_max"], params["min_df"], params["seed"]
    )

    modeles = racine / "models"
    modeles.mkdir(parents=True, exist_ok=True)
    joblib.dump(modele, modeles / "sentiment.joblib")
    metriques = modeles / "metrics.json"
    metriques.write_text(json.dumps({"f1_macro": round(f1, 4)}, indent=2), encoding="utf-8")

    if uri_suivi:
        mlflow.set_tracking_uri(uri_suivi)
    # `mlflow run` transmet le run qu'il a créé par MLFLOW_RUN_ID : on le reprend au lieu d'en créer un second.
    run_imposé = os.environ.get("MLFLOW_RUN_ID")
    if run_imposé:
        contexte = mlflow.start_run(run_id=run_imposé)
    else:
        mlflow.set_experiment(EXPERIENCE)
        contexte = mlflow.start_run(run_name=f"tfidf-logreg-ngram{params['ngram_max']}")
    with contexte as run:
        mlflow.log_param("ngram_range", f"1-{params['ngram_max']}")
        mlflow.log_param("min_df", params["min_df"])
        mlflow.log_param("seed", params["seed"])
        mlflow.log_metric("f1_macro", f1)
        mlflow.log_artifact(str(metriques))
        mlflow.sklearn.log_model(modele, name="model")
        run_id = run.info.run_id

    print(f"F1 macro (test) : {f1:.4f} | run MLflow : {run_id}")
    return f1, run_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngram-max", type=int, default=None, help="remplace train.ngram_max de params.yaml")
    args = parser.parse_args()
    main(ngram_max=args.ngram_max)
