"""Entraîne le modèle servi par l'API : python -m src.train -> models/model.joblib.

Même pipeline et même découpage que le TP5 (TF-IDF (1,2) + régression logistique, graine 42,
test stratifié de 25 %), sur les avis positifs et négatifs du jeu de démonstration : l'API
répond positif ou négatif, comme le contrat des TP 1 à 4.
"""
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from src.prepare import preparer

from src.make_demo import generer

MODELE = Path("models/model.joblib")


def main() -> float:
    df = generer()
    df = df[df["label"] != "neutre"]
    train, test = preparer(df, seed=42, test_size=0.25)
    pipeline = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
                         ("clf", LogisticRegression(max_iter=1000, random_state=42))])
    pipeline.fit(train["text"], train["label"])
    f1 = f1_score(test["label"], pipeline.predict(test["text"]), average="macro")
    MODELE.parent.mkdir(exist_ok=True)
    joblib.dump(pipeline, MODELE)
    print(f"{len(train)} avis d'entraînement, {len(test)} de test ; F1 macro {f1:.3f} -> {MODELE}")
    return f1


if __name__ == "__main__":
    main()
