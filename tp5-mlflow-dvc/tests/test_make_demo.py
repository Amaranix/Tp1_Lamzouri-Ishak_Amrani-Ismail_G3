"""Étape 0 : le jeu de démonstration doit être complet et reproductible."""

from make_demo import NOMBRE_AVIS, generer


def test_nombre_d_avis_et_colonnes():
    df = generer()
    assert len(df) == NOMBRE_AVIS == 290
    assert list(df.columns) == ["text", "label"]


def test_labels_autorises():
    assert set(generer()["label"]) == {"positif", "neutre", "negatif"}


def test_avis_uniques():
    df = generer()
    assert df["text"].is_unique


def test_reproductible_avec_la_meme_graine():
    assert generer().equals(generer())
