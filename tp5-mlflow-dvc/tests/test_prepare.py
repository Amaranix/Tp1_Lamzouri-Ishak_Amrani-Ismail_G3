"""Étape prepare : nettoyage, doublons et découpage stratifié."""

import pandas as pd
import pytest

from make_demo import generer
from prepare import nettoyer, preparer


@pytest.mark.parametrize(
    "brut, attendu",
    [
        ("  Le   service est bon  ", "Le service est bon"),
        ("ligne\tavec\ttabulations", "ligne avec tabulations"),
        (None, ""),
        (float("nan"), ""),
    ],
)
def test_nettoyer(brut, attendu):
    assert nettoyer(brut) == attendu


def test_doublons_et_textes_vides_sont_retires():
    # Deux avis valides par classe, pour que le découpage stratifié reste possible.
    df = pd.DataFrame(
        {
            "text": [
                "Bon produit", "Bon produit", "Très bon service", "Très bon service",
                "Mauvais produit", "Mauvais produit", "Service lent", "Service lent",
                "Service correct", "Service correct", "Produit moyen", "Produit moyen",
                "   ", None,
            ],
            "label": ["positif"] * 4 + ["negatif"] * 4 + ["neutre"] * 4 + ["neutre"] * 2,
        }
    )
    train, test = preparer(df, seed=0, test_size=0.5)
    # Vides et doublons retirés : 6 avis uniques, deux par classe.
    assert len(train) + len(test) == 6
    assert train["text"].is_unique and test["text"].is_unique
    assert set(train["text"]).isdisjoint(set(test["text"]))


def test_decoupage_stratifie_et_sans_recouvrement():
    df = generer()
    train, test = preparer(df, seed=42, test_size=0.25)
    assert set(train["text"]).isdisjoint(set(test["text"]))
    assert abs(len(test) / len(df) - 0.25) < 0.03
    # Chaque classe est présente dans le jeu de test.
    assert set(test["label"]) == {"positif", "neutre", "negatif"}


def test_graine_fixe_donne_le_meme_decoupage():
    df = generer()
    a_train, _ = preparer(df, seed=42, test_size=0.25)
    b_train, _ = preparer(df, seed=42, test_size=0.25)
    assert a_train.equals(b_train)
