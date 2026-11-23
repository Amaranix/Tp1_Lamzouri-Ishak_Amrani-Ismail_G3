"""Prédiction du sentiment d'un ou plusieurs avis.

Deux sources de modèle :
  - le fichier local models/sentiment.joblib (par défaut) ;
  - le registre MLflow, alias `champion` : models:/sentiment@champion (option --registre).

Exemples :
  python src/predict.py "Le service est excellent, je recommande."
  python src/predict.py --registre "Le livre est décevant."
"""

import argparse
from pathlib import Path

import joblib

ROOT = Path(__file__).resolve().parents[1]
MODELE_LOCAL = ROOT / "models" / "sentiment.joblib"
URI_REGISTRE = "models:/sentiment@champion"


def charger(source: Path = MODELE_LOCAL):
    """Charge le pipeline sauvegardé par l'étape train."""
    return joblib.load(source)


def charger_registre(uri: str = URI_REGISTRE):
    """Charge la version désignée par l'alias `champion` dans le registre MLflow."""
    import mlflow.pyfunc

    return mlflow.pyfunc.load_model(uri)


def predire(textes: list[str], modele) -> list[str]:
    """Retourne une étiquette par texte. Le modèle attend une liste de chaînes."""
    return [str(etiquette) for etiquette in modele.predict(textes)]


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("textes", nargs="+", help="un ou plusieurs avis à classer")
    parser.add_argument("--registre", action="store_true", help="utiliser l'alias champion du registre")
    args = parser.parse_args(argv)

    modele = charger_registre() if args.registre else charger()
    for texte, etiquette in zip(args.textes, predire(args.textes, modele), strict=True):
        print(f"{etiquette}\t{texte}")


if __name__ == "__main__":
    main()
