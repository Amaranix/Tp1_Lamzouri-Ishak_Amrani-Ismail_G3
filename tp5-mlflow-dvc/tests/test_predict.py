"""Prédiction : chaque avis reçoit une étiquette connue, dans l'ordre des entrées."""

import pytest

from predict import charger, predire
from train import main as entrainer_projet

ETIQUETTES = {"positif", "neutre", "negatif"}


@pytest.fixture
def modele(projet_temporaire):
    entrainer_projet(racine=projet_temporaire, uri_suivi=None)
    return charger(projet_temporaire / "models" / "sentiment.joblib")


def test_une_etiquette_par_avis(modele):
    avis = ["Le service est excellent.", "Le livre est décevant.", "Le café est correct sans plus."]
    etiquettes = predire(avis, modele)
    assert len(etiquettes) == len(avis)
    assert set(etiquettes) <= ETIQUETTES


def test_avis_positif_avec_vocabulaire_appris(modele):
    # « excellent » fait partie du vocabulaire d'entraînement ; « excellente » non.
    assert predire(["Le film est excellent, je recommande."], modele)[0] == "positif"


def test_avis_negatif_donne_plus_de_poids_au_negatif_qu_au_positif(modele):
    # Le modèle est jeune (290 avis) : on vérifie l'orientation des probabilités,
    # pas une étiquette exacte, qui dépendrait de la classe majoritaire « neutre ».
    proba = dict(zip(modele.classes_, modele.predict_proba(["Le service est décevant."])[0], strict=True))
    assert proba["negatif"] > proba["positif"]
