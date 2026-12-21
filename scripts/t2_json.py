"""T2 : sortie JSON validée par Pydantic, avec une erreur provoquée puis corrigée par la relance."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm.client import LLMClient  # noqa: E402
from rag.schemas import RagAnswer  # noqa: E402
from rag.structured import ask_structured  # noqa: E402


class ClientBavard(LLMClient):
    """Affiche chaque sortie brute du modèle, pour voir la relance."""
    essai = 0

    def chat(self, system, user, *, json_mode=False, schema=None):
        brut = super().chat(system, user, json_mode=json_mode, schema=schema)
        self.essai += 1
        if self.essai == 1:
            objet = json.loads(brut)
            objet["confiance"] = 1.5
            brut = json.dumps(objet, ensure_ascii=False)
        print(f"--- essai {self.essai} ({self.last_latency_s:.1f} s) ---\n{brut}\n")
        return brut


llm = ClientBavard()
try:
    r = ask_structured(
        llm, RagAnswer,
        system="Tu remplis une fiche JSON à partir de l'exemple fourni en respectant les valeurs.",
        user='Décris en une phrase un conteneur Docker en suivant cette fiche : '
             '{"reponse":"Un conteneur est une instance en exécution.",'
             '"citations":[{"source":"TP6_enonce.md","section":"Contexte",'
             '"extrait":"vous la lancez dans un conteneur"}],'
             '"confiance":0.8,"hors_corpus":false}',
    )
    print(f"objet validé après {llm.essai} essai(s) : confiance = {r.confiance}, "
          f"{len(r.citations)} citation(s), hors_corpus = {r.hors_corpus}")
except Exception as err:  # noqa: BLE001  on veut voir l'erreur finale, quelle qu'elle soit
    print(f"échec après {llm.essai} essai(s) : {type(err).__name__}\n{err}")
    sys.exit(1)
