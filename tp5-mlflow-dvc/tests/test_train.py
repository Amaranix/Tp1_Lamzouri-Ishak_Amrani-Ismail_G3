"""Étape train : modèle, métriques et sauvegarde (sans suivi MLflow ici)."""

import json

import joblib
import pandas as pd
import pytest

from train import construire_pipeline, entrainer


@pytest.fixture
def jeux(projet_temporaire):
    prepare = projet_temporaire / "data" / "prepared"
    return pd.read_csv(prepare / "train.csv"), pd.read_csv(prepare / "test.csv")


def test_f1_macro_dans_l_intervalle(jeux):
    train_df, test_df = jeux
    _, f1 = entrainer(train_df, test_df, ngram_max=2, min_df=2, seed=42)
    assert 0.0 <= f1 <= 1.0


def test_ngram_max_elargit_le_vocabulaire(jeux):
    train_df, _ = jeux
    petit = construire_pipeline(1, 2, 42).fit(train_df["text"], train_df["label"])
    grand = construire_pipeline(2, 2, 42).fit(train_df["text"], train_df["label"])
    taille_1 = len(petit.named_steps["tfidf"].vocabulary_)
    taille_2 = len(grand.named_steps["tfidf"].vocabulary_)
    assert taille_2 > taille_1


def test_meme_graine_meme_resultat(jeux):
    train_df, test_df = jeux
    _, f1_a = entrainer(train_df, test_df, 2, 2, 42)
    _, f1_b = entrainer(train_df, test_df, 2, 2, 42)
    assert f1_a == f1_b


def test_les_fichiers_de_sortie_existent(projet_temporaire):
    from train import main

    f1, run_id = main(racine=projet_temporaire, uri_suivi=None)
    modele = joblib.load(projet_temporaire / "models" / "sentiment.joblib")
    metriques = json.loads((projet_temporaire / "models" / "metrics.json").read_text(encoding="utf-8"))
    assert hasattr(modele, "predict")
    assert metriques == {"f1_macro": round(f1, 4)}
    assert run_id


@pytest.mark.parametrize("ngram_max", [0, -1])
def test_ngram_max_inferieur_a_1_refuse(ngram_max):
    """Exercice 1 : un n-gramme de taille 0 n'a pas de sens, on le refuse dès la construction."""
    with pytest.raises(ValueError, match="ngram_max"):
        construire_pipeline(ngram_max, 2, 42)
