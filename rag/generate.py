"""Génération : prompt avec contexte délimité, réponse JSON validée, citations vérifiées."""
from __future__ import annotations

import os
import re
import threading

from openai import APIError

from llm.client import LLMClient
from rag.prompts import SYSTEM_RAG
from rag.retrieve import Hit, Retriever
from rag.schemas import Citation, RagAnswer, RagDraft
from rag.structured import ask_structured

SEUIL_PERTINENCE = float(os.getenv("RAG_SEUIL", "0.60"))   # garde-fou grossier : en dessous, abstention sans appel LLM
NOTE_INDIVIDUELLE = re.compile(
    r"\b(?:(?:quelle est|connaître|donne-moi|voir|affiche)\s+(?:ma note|mon score)"
    r"|(?:note|score)\s+ai-je\s+(?:obtenu[e]?|reçu[e]?|eu)"
    r"|combien de points\s+(?:ai-je|j['’]ai)\s+(?:obtenu[s]?|reçu[s]?|eu))\b",
    re.IGNORECASE,
)


def formater_contexte(hits: list[Hit]) -> str:
    """Chaque passage est numéroté et délimité ; la source est donnée pour la citation."""
    blocs = []
    for i, h in enumerate(hits, 1):
        blocs.append(f'<passage n="{i}" source="{h.source}" section="{h.section}">\n{h.texte}\n</passage>')
    return "<contexte>\n" + "\n".join(blocs) + "\n</contexte>"


def verifier_citations(reponse: RagDraft, hits: list[Hit]) -> tuple[RagAnswer, list[Citation]]:
    """Garde les citations dont l'extrait figure vraiment dans un passage fourni."""
    def normal(s: str) -> str:
        return " ".join(s.split()).lower()

    def trouver(extrait: str, passages: list[Hit]) -> Hit | None:
        cle = normal(extrait)
        return next((h for h in passages if cle and cle not in normal(h.section) and cle in normal(h.texte)), None)

    # Plusieurs passages peuvent venir du même fichier : on les garde tous.
    textes: dict[str, list[Hit]] = {}
    for h in hits:
        textes.setdefault(h.source, []).append(h)
    valides, rejetees = [], []
    for c in reponse.citations:
        passage = trouver(c.extrait, textes.get(c.source, []))
        if passage is not None:
            valides.append(c.model_copy(update={"section": passage.section}))
        else:
            rejetees.append(c)

    if not reponse.hors_corpus and not valides:
        # Rattache une commande déjà recopiée dans la réponse à sa source.
        for code in re.findall(r"`([^`\r\n]+)`", reponse.reponse):
            extrait = code.strip()
            if len(extrait) <= 300 and len(extrait.split()) >= 2 and (passage := trouver(extrait, hits)) is not None:
                valides.append(Citation(source=passage.source, section=passage.section, extrait=extrait))

    if reponse.hors_corpus:
        return RagAnswer(reponse=reponse.reponse, citations=[], confiance=0.0, hors_corpus=True), rejetees
    if valides:
        return RagAnswer(reponse=reponse.reponse, citations=valides, confiance=reponse.confiance), rejetees
    return RagAnswer(
        reponse="Je ne peux pas étayer de réponse à partir des passages du cours.",
        citations=[], confiance=0.0, hors_corpus=True,
    ), rejetees


class RagPipeline:
    def __init__(self, llm: LLMClient | None = None, retriever: Retriever | None = None) -> None:
        self.llm = llm or LLMClient(local_only=True)
        self.retriever = retriever or Retriever()
        self._generation = threading.Lock()

    def ask(self, question: str, k: int = 4, tp: str | None = None) -> dict:
        if NOTE_INDIVIDUELLE.search(question):
            reponse = RagAnswer(
                reponse="Le corpus contient les barèmes du cours. Aucun résultat individuel n’y figure.",
                confiance=0.0, hors_corpus=True,
            )
            return {"answer": reponse.model_dump(), "hits": [], "citations_rejetees": 0, "llm_appele": False}
        hits = self.retriever.search(question, k=k, tp=tp)
        if not hits or hits[0].score < SEUIL_PERTINENCE:
            reponse = RagAnswer(
                reponse="Le cours ne semble pas traiter cette question.",
                citations=[], confiance=0.0, hors_corpus=True,
            )
            return {"answer": reponse.model_dump(), "hits": [h.__dict__ for h in hits], "citations_rejetees": 0, "llm_appele": False}

        user = formater_contexte(hits) + f"\n\nQuestion : {question}"
        with self._generation:
            try:
                brute = ask_structured(self.llm, RagDraft, SYSTEM_RAG, user)
                latence = round(self.llm.last_latency_s, 2)
                if brute.hors_corpus:
                    brute = RagAnswer(reponse="Les passages du cours ne permettent pas de répondre.",
                                      citations=[], confiance=0.0, hors_corpus=True)
            except (APIError, ValueError, OSError) as err:
                brute = RagAnswer(reponse=f"Réponse indisponible ({type(err).__name__}).",
                                  citations=[], confiance=0.0, hors_corpus=True)
                latence = None
        reponse, rejetees = verifier_citations(brute, hits)
        return {
            "answer": reponse.model_dump(),
            "hits": [h.__dict__ for h in hits],
            "citations_rejetees": len(rejetees),
            "llm_appele": True,
            "latence_s": latence,
        }
