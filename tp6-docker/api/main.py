"""API de sentiment-app : GET /health et POST /predict (état de fin du TP5, servi par le TP6)."""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator

from api import model


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    model.load_model()  # modèle absent : l'API refuse de démarrer, vite et clairement
    yield


app = FastAPI(title="sentiment-app", version="0.6.0", lifespan=lifespan)


class Avis(BaseModel):
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text")
    @classmethod
    def pas_vide(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("texte vide")
        return v


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model_loaded": model.est_charge()}


@app.post("/predict")
def predict(avis: Avis) -> dict:
    return model.predict(avis.text)
