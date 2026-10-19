"""Raccord entre l'API et le modèle entraîné au TP2.

L'API n'entraîne rien et ne connaît pas scikit-learn : elle appelle la fonction
predict() de src/predict.py, qui charge models/sentiment.joblib une seule fois.
"""
import sys
from pathlib import Path
from typing import Literal, TypedDict

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from predict import charger_modele  # noqa: E402
from predict import predict as _predict  # noqa: E402

SEUIL_ABSTENTION = 0.60
LabelType = Literal["POSITIVE", "NEGATIVE", "INDETERMINE"]


class PredictResult(TypedDict):
    label: LabelType
    score: float
    text: str


class SentimentClassifier:
    """Enveloppe du modèle TP2 avec l'interface attendue par l'API."""

    model_name = "tfidf-logreg (TP2, models/sentiment.joblib)"

    def __init__(self) -> None:
        pipeline = charger_modele()  # échoue immédiatement si le joblib manque : on ne démarre pas sans modèle
        # Correspondance explicite vérifiée au démarrage
        classes = set(pipeline.classes_)
        classes_attendues = {"positive", "negative"}
        if not classes.issubset(classes_attendues):
            raise ValueError(f"Classes du modèle inconnues : {classes}")

    def predict(self, text: str) -> PredictResult:
        """Renvoie {'label': 'POSITIVE'|'NEGATIVE'|'INDETERMINE', 'score': float, 'text': aperçu}."""
        r = _predict(text)  # lève ValueError si le texte est vide
        score = float(r["score"])
        raw_label = str(r["label"]).lower()

        # Correspondance explicite sans .upper() sauvage
        if score < SEUIL_ABSTENTION:
            label: LabelType = "INDETERMINE"
        elif raw_label == "positive":
            label = "POSITIVE"
        elif raw_label == "negative":
            label = "NEGATIVE"
        else:
            label = "INDETERMINE"

        return {"label": label, "score": score, "text": text[:100]}


def load_model() -> SentimentClassifier:
    """Construit le classifier (le cache de chargement est dans src/predict.py)."""
    return SentimentClassifier()
