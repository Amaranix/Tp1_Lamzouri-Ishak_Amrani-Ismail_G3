"""Pont entre l'API et le paquet sentiment_app.

L'API importe le paquet comme n'importe quelle dépendance installée,
sans manipulation manuelle des chemins d'importation.
"""
from typing import Literal, TypedDict

from sentiment_app.predict import SEUIL_ABSTENTION, charger_modele

LabelType = Literal["POSITIVE", "NEGATIVE", "INDETERMINE"]


class PredictResult(TypedDict):
    label: LabelType
    score: float
    text: str


class SentimentClassifier:
    """Enveloppe du modèle TP2 avec l'interface attendue par l'API."""

    model_name = "tfidf-logreg (TP2, models/sentiment.joblib)"

    def __init__(self) -> None:
        pipeline = charger_modele()
        # Correspondance explicite vérifiée au démarrage
        classes = set(pipeline.classes_)
        classes_attendues = {"positive", "negative"}
        if not classes.issubset(classes_attendues):
            raise ValueError(f"Classes du modèle inconnues : {classes}")
        self.pipeline = pipeline

    def predict(self, text: str) -> PredictResult:
        """Renvoie {'label': 'POSITIVE'|'NEGATIVE'|'INDETERMINE', 'score': float, 'text': aperçu}."""
        if not isinstance(text, str) or not text.strip():
            raise ValueError("texte vide")
        probas = self.pipeline.predict_proba([text])[0]
        idx = int(probas.argmax())
        score = round(float(probas[idx]), 4)
        raw_label = str(self.pipeline.classes_[idx]).lower()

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
    """Construit le classifier."""
    return SentimentClassifier()


def predict(classifier: SentimentClassifier, text: str) -> PredictResult:
    """Classe un texte avec le modèle déjà chargé."""
    return classifier.predict(text)
