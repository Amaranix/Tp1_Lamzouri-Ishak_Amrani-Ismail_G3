"""Ingestion : lit data/corpus/*.md, découpe, encode, insère dans ChromaDB.

    python -m rag.ingest                 corpus par défaut (data/corpus)
    python -m rag.ingest --vider         efface l'index avant d'ingérer

Variable RAG_NETTOYER (défaut 1) : à 0, les commentaires HTML ne sont PAS retirés (exercice T8).
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from rag.chunking import decouper
from rag.index import Embedder, ajouter, get_collection

CORPUS_DIR = Path("data/corpus")
TP_DANS_NOM = re.compile(r"(TP\d+)", re.IGNORECASE)


def tp_depuis_nom(nom: str) -> str:
    m = TP_DANS_NOM.search(nom)
    return m.group(1).upper() if m else "AUTRE"


def nettoyer(texte: str) -> str:
    """Retire les commentaires HTML : invisibles pour le lecteur, lisibles par le modèle."""
    if os.getenv("RAG_NETTOYER", "1") != "1":
        return texte
    return re.sub(r"<!--.*?-->", "", texte, flags=re.DOTALL)


def ingerer(corpus_dir: Path = CORPUS_DIR, col=None, emb: Embedder | None = None) -> dict[str, dict]:
    emb = emb or Embedder()
    col = col if col is not None else get_collection()
    bilan: dict[str, dict] = {}
    dossier = Path(corpus_dir)
    if not dossier.is_dir():
        raise FileNotFoundError(dossier)
    fichiers = sorted(dossier.glob("*.md"))
    for f in fichiers:
        chunks = decouper(nettoyer(f.read_text(encoding="utf-8-sig")), source=f.name, tp=tp_depuis_nom(f.name))
        existants = set(col.get(where={"source": f.name}, include=[])["ids"])
        n = ajouter(col, emb, chunks)
        obsoletes = existants - {c.metadata["chunk_id"] for c in chunks}
        if obsoletes:
            col.delete(ids=sorted(obsoletes))
        bilan[f.name] = {"chunks": n, "tronques": emb.trop_longs([c.texte for c in chunks])}
    sources_indexees = {meta["source"] for meta in col.get(include=["metadatas"])["metadatas"]}
    for source in sources_indexees - bilan.keys():
        col.delete(where={"source": source})
    return bilan


if __name__ == "__main__":
    col = get_collection()
    if "--vider" in sys.argv:
        ids = col.get()["ids"]
        if ids:
            col.delete(ids=ids)
    for nom, b in ingerer(col=col).items():
        print(f"{b['chunks']:4d} chunks dont {b['tronques']:2d} tronqués  {nom}")
    print(f"total dans l'index : {col.count()}")
