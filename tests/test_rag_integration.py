"""Branchement du routeur TP7 dans les applications FastAPI."""
import sys
from types import ModuleType, SimpleNamespace

from fastapi.testclient import TestClient

from api.main import app
from api.rag_main import app as rag_app


class PipelineLocal:
    def __init__(self):
        col = SimpleNamespace(count=lambda: 1, name="cours")
        self.retriever = SimpleNamespace(col=col, emb=object())
        self.llm = SimpleNamespace(config=SimpleNamespace(model="faux", is_local=True))

    def ask(self, question, *, k, tp):
        assert (question, k, tp) == ("Une question", 2, "TP7")
        return {
            "answer": {"reponse": "Le cours ne traite pas cette question.",
                       "citations": [], "confiance": 0.0, "hors_corpus": True},
            "hits": [{"source": "TP7.md", "section": "Introduction", "score": 0.421}],
            "llm_appele": False,
            "citations_rejetees": 0,
        }


def test_rag_facultatif_sur_api_de_sentiment(monkeypatch):
    monkeypatch.delenv("RAG_ENABLED", raising=False)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.post("/v1/rag/ask", json={"question": "Une question"}).status_code == 503
        assert client.post("/v1/rag/ask", json={"question": "    "}).status_code == 422
        assert client.get("/v1/rag/stats").status_code == 503
        assert client.post("/v1/rag/ingest").status_code == 503


def test_rag_active_sur_les_deux_applications(monkeypatch):
    generation = ModuleType("rag.generate")
    generation.RagPipeline = PipelineLocal
    ingestion = ModuleType("rag.ingest")
    ingestion.ingerer = lambda *, col, emb: {"TP7.md": {"chunks": 1, "tronques": 0}}
    monkeypatch.setitem(sys.modules, generation.__name__, generation)
    monkeypatch.setitem(sys.modules, ingestion.__name__, ingestion)
    monkeypatch.setenv("RAG_ENABLED", "1")

    for application in (app, rag_app):
        with TestClient(application) as client:
            assert client.get("/health").status_code == 200
            stats = client.get("/v1/rag/stats")
            assert stats.json() == {"collection": "cours", "chunks": 1,
                                    "modele_llm": "faux", "local": True}
            assert client.post("/v1/rag/ingest").json()["total"] == 1
            response = client.post("/v1/rag/ask", json={"question": " Une question ", "tp": "TP7", "k": 2})
            assert response.status_code == 200
            assert response.json()["sources"][0]["score"] == 0.42
            assert response.json()["answer"]["hors_corpus"]
