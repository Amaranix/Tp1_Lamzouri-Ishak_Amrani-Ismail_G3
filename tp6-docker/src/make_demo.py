"""Génère le jeu de démonstration data/demo_reviews.csv (290 avis en français).

Le jeu est reproductible : la graine fixe garantit le même fichier à chaque exécution.
Colonnes : text (l'avis), label (positif, neutre ou negatif).
"""

import argparse
import random
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GRAINE = 42
NOMBRE_AVIS = 290
PART_AVIS_MIXTES = 0.3  # part des avis positifs ou négatifs rendus mixtes (label neutre)

SUJETS = [
    "Le service", "La livraison", "Le produit", "L'application", "Le support",
    "Le restaurant", "Le film", "Le livre", "L'hôtel", "Le café",
]
ADJECTIFS = {
    "positif": [
        "est excellent", "est très agréable", "dépasse mes attentes",
        "est rapide et fiable", "m'a beaucoup plu", "est parfait", "est impeccable",
    ],
    "negatif": [
        "est décevant", "est très lent", "ne fonctionne pas bien",
        "est de mauvaise qualité", "m'a beaucoup déçu", "est inacceptable",
        "bugue sans arrêt",
    ],
    "neutre": [
        "est correct sans plus", "est moyen", "tient ses promesses sans surprise",
        "est dans la moyenne", "ne m'a ni plu ni déplu",
    ],
}
FINALES = [
    "", ", je recommande", ", je ne reviendrai pas", ", à voir avec le temps",
    " malgré quelques détails", ", merci à l'équipe", " pour le prix",
]


def generer(nombre: int = NOMBRE_AVIS, graine: int = GRAINE) -> pd.DataFrame:
    """Retourne un DataFrame de `nombre` avis uniques, équilibrés entre les classes."""
    hasard = random.Random(graine)
    classes = ["positif", "negatif", "neutre"]
    lignes, vus = [], set()
    i = 0
    while len(lignes) < nombre:
        classe = classes[i % len(classes)]
        i += 1
        sujet = hasard.choice(SUJETS)
        finale = hasard.choice(FINALES)
        if classe != "neutre" and hasard.random() < PART_AVIS_MIXTES:
            # Avis mixte : une critique qui contredit l'éloge, étiquette neutre.
            autre = "negatif" if classe == "positif" else "positif"
            texte = (
                f"{sujet} {hasard.choice(ADJECTIFS[classe])} mais "
                f"{hasard.choice(ADJECTIFS[autre])}{finale}."
            )
            classe = "neutre"
        else:
            texte = f"{sujet} {hasard.choice(ADJECTIFS[classe])}{finale}."
        if texte in vus:
            continue
        vus.add(texte)
        lignes.append({"text": texte, "label": classe})
    return pd.DataFrame(lignes)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sortie", type=Path, default=ROOT / "data" / "demo_reviews.csv")
    args = parser.parse_args(argv)
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    df = generer()
    df.to_csv(args.sortie, index=False, encoding="utf-8")
    print(f"{len(df)} avis écrits dans {args.sortie}")


if __name__ == "__main__":
    main()
