"""Figures du compte rendu final, recalculées sur le modèle versionné (models/metrics.json).

Usage : python scripts/figures_compte_rendu.py
Produit docs/images/matrice_confusion.png et docs/images/courbe_seuil.png
"""
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import ConfusionMatrixDisplay  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
SORTIE = RACINE / "docs" / "images"

# même découpage que src/train.py : 20 % de test, stratifié, graine 42
df = pd.read_csv(RACINE / "data" / "demo_reviews.csv")
_, X_test, _, y_test = train_test_split(df["review"], df["label"], test_size=0.2,
                                        random_state=42, stratify=df["label"])
modele = joblib.load(RACINE / "models" / "sentiment.joblib")
SORTIE.mkdir(parents=True, exist_ok=True)

fig, ax = plt.subplots(figsize=(4.6, 4))
ConfusionMatrixDisplay.from_predictions(y_test, modele.predict(X_test), ax=ax, cmap="Blues",
                                        colorbar=False, display_labels=["négatif", "positif"])
ax.set(title=f"Jeu de démonstration, {len(y_test)} avis de test", xlabel="Prédiction", ylabel="Vérité")
fig.tight_layout()
fig.savefig(SORTIE / "matrice_confusion.png", dpi=150)

scores = modele.predict_proba(X_test).max(axis=1)
justes = modele.predict(X_test) == y_test.to_numpy()
seuils = np.round(np.arange(0.50, 0.86, 0.05), 2)
part = [(scores >= s).mean() * 100 for s in seuils]
exact = [justes[scores >= s].mean() * 100 for s in seuils]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(seuils, part, "o-", label="avis traités sans humain (%)")
ax.plot(seuils, exact, "s-", label="exactitude sur ces avis (%)")
ax.axvline(0.60, color="grey", ls="--")
ax.annotate("seuil retenu : 0,60\n42 avis (72 %), 2 erreurs", (0.60, 55), xytext=(0.64, 40))
ax.set(xlabel="seuil de confiance", ylabel="%", ylim=(0, 105), title="Effet du seuil d'abstention (58 avis)")
ax.legend(loc="lower left")
fig.tight_layout()
fig.savefig(SORTIE / "courbe_seuil.png", dpi=150)
print(f"{SORTIE / 'matrice_confusion.png'}\n{SORTIE / 'courbe_seuil.png'}")
