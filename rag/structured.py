"""Appel LLM avec sortie JSON validée par un schéma Pydantic, et relance ciblée."""
from __future__ import annotations

from typing import TypeVar

from pydantic import BaseModel, ValidationError

from llm.client import LLMClient

T = TypeVar("T", bound=BaseModel)

CONSIGNE_FORMAT = (
    "Produis uniquement l'objet JSON de réponse. "
    "Fournis les quatre champs : reponse, citations, confiance et hors_corpus. "
    "La confiance est un nombre entre 0 et 1, par exemple 0.8, sans pourcentage. "
    "Une réponse fondée sur le cours doit comporter une citation exacte. "
    "En cas d'abstention, utilise hors_corpus=true et citations=[]."
)


def ask_structured(llm: LLMClient, schema: type[T], system: str, user: str, *, essais: int = 2) -> T:
    """Renvoie une instance validée de `schema`, ou lève la dernière erreur après `essais` tentatives."""
    system_complet = system + "\n\n" + CONSIGNE_FORMAT
    format_json = schema.model_json_schema(mode="serialization")
    message = user
    derniere_erreur: Exception | None = None
    for _ in range(essais):
        brut = llm.chat(system_complet, message, json_mode=True, schema=format_json)
        try:
            return schema.model_validate_json(brut)
        except (ValidationError, ValueError) as err:
            derniere_erreur = err
            # Les champs fautifs suffisent pour guider la correction sans recopier leurs valeurs.
            erreurs = (
                err.errors(include_input=False, include_url=False)
                if isinstance(err, ValidationError) else str(err)
            )
            message = (
                f"{user}\n\nVoici les erreurs de validation de ta réponse précédente :\n{erreurs}\n"
                "Produis une nouvelle réponse conforme, uniquement en JSON."
            )
    assert derniere_erreur is not None
    raise derniere_erreur
