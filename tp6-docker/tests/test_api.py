"""Les 5 tests de l'API (contrat de fin du TP5)."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.skipif(not Path("models/model.joblib").exists(),
                                reason="modèle absent : python -m src.train")


@pytest.fixture(scope="module")
def client():
    from api.main import app
    with TestClient(app) as c:  # le with déclenche lifespan, donc le chargement du modèle
        yield c


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "model_loaded": True}


def test_avis_positif(client):
    r = client.post("/predict", json={"text": "Excellent produit je recommande vivement"})
    assert r.status_code == 200 and r.json()["label"] == "positif"


def test_avis_negatif(client):
    r = client.post("/predict", json={"text": "Service client lamentable je suis très déçu"})
    assert r.status_code == 200 and r.json()["label"] == "negatif"


def test_confiance_entre_0_et_1(client):
    assert 0 <= client.post("/predict", json={"text": "Livraison correcte"}).json()["confidence"] <= 1


def test_texte_vide_ou_blanc_refuse_422(client):
    assert all(client.post("/predict", json={"text": t}).status_code == 422 for t in ("", "   "))
