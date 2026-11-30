"""Chargement du modèle de sentiment (TP6 : chemin lu dans l'environnement)."""
import logging
import os
from pathlib import Path

import joblib

logger = logging.getLogger("uvicorn.error")

# principe des 12 facteurs : la configuration vient de l'environnement, le défaut sert au poste
MODEL_PATH = Path(os.getenv("MODEL_PATH", "models/model.joblib"))

_modele = None


def load_model(path: Path | None = None):
    global _modele
    chemin = Path(path) if path else MODEL_PATH
    _modele = joblib.load(chemin)
    logger.info("Modèle chargé depuis %s", chemin)
    return _modele


def predict(texte: str) -> dict:
    proba = _modele.predict_proba([texte])[0]
    i = int(proba.argmax())
    return {"label": str(_modele.classes_[i]), "confidence": round(float(proba[i]), 4)}


def est_charge() -> bool:
    return _modele is not None
