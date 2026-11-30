# Semaine 4 — Tests approfondis et qualité de l’API

Ishak Lamzouri et Ismail Amrani, groupe 3. Les résultats ci-dessous proviennent des contrôles T21 à T27 consignés dans le [journal du binôme](journal-tp1-tp6.md#tp4--tests-approfondis-et-qualité).

## 1. Couverture

Au départ, la couverture de `api/` était de **91 %**. Le relevé de l’étape A signalait les lignes 49, 77–79 et 85–87 de la version de `api/main.py` utilisée en séance. Les cas manquants concernaient le modèle absent de l’état de l’application (HTTP 503), la panne du modèle qui doit répondre HTTP 500 et le lancement manuel du module. [Relevé T21](captures/tp4-t21-couverture.png)

Après les tests d’intégration, la couverture est montée à **97,83 %**, au-dessus du seuil de 95 %. Le bloc `if __name__ == "__main__"` est exclu de la mesure, car il sert au lancement manuel. Les tests exécutent le démarrage FastAPI via `TestClient` et vérifient les réponses 503 et 500. [Relevé T26](captures/tp4-t26-couverture.png)

## 2. Défauts trouvés

| Symptôme | Test qui l'a révélé | Correction |
| --- | --- | --- |
| Des textes composés de blancs, dont `\r` et `\x85`, donnaient un 422 dont le format différait de celui du texte vide. | Cas paramétrés et propriété Hypothesis dans `tests/test_limites.py`. | Normaliser avec `str.strip()` dans le schéma pour produire un 422 Pydantic uniforme. La suite ciblée a donné 11 tests réussis sur trois exécutions. |
| Une `ValueError` interne au modèle était traitée comme une erreur de saisie. | `test_modele_en_panne_repond_500` dans `tests/test_integration.py`. | Journaliser l’exception côté serveur et renvoyer un HTTP 500. Le 422 reste réservé au contrat d’entrée. |
| Le modèle imposait une étiquette à un avis dont la confiance était proche de 50 %. | Courbe du seuil et essai sur « xqzvb wlkptr grombu ». | Renvoyer `INDETERMINE` sous le seuil de 0,60 pour confier le cas à un humain. |

## 3. Seuil d'abstention

Courbe mesurée sur les 58 avis de test du jeu de démonstration.

| Seuil | Avis traités par l’API | Exactitude sur ces avis | Erreurs franches | Avis transmis à un humain |
| --- | ---: | ---: | ---: | ---: |
| 0,50 | 58 | 87,9 % | 7 | 0 |
| 0,60 | 42 | 95,2 % | 2 | 16 |

Avec le seuil de **0,60**, 16 avis sur 58, soit **27,6 %**, nécessitent une revue. Ce réglage évite cinq des sept erreurs franches observées à 0,50 et traite automatiquement 42 avis. Le texte inventé a obtenu un score de 0,5162 et l’étiquette `INDETERMINE`. [Courbe T24](captures/tp4-t24-courbe.png) · [Essai d’abstention](captures/tp4-t24-indetermine.png)

## 4. Jeu d'or

Sur **20 avis**, `python src/bilan_jeu_or.py` relève **7 réponses justes, 11 abstentions et 2 erreurs franches déclarées**. Les cas difficiles font ressortir le coût en revue humaine et les erreurs qui restent malgré le seuil. Les deux avis mal classés sont gardés et déclarés avec `xfail(strict=True)`. Un changement de leur résultat oblige à revoir le test. La suite ciblée a donné `19 passed, 2 xfailed`. [Bilan T25](captures/tp4-t25-jeu-or.png)

## 5. Outils statiques

Au départ, Ruff a relevé **21 remarques** et mypy a réussi sur quatre fichiers. Les outils statiques n’avaient signalé aucun des défauts de comportement du tableau. Les propriétés et les tests d’intégration ont exposé ces cas en exécutant l’API.

À la fin, `ruff check .` a donné `All checks passed!`, `mypy api` a réussi et la suite a donné `86 passed, 2 xfailed`. Le crochet pre-commit a aussi refusé un commit fautif pendant le contrôle T27. [Crochet](captures/tp4-t27-pre-commit.png) · [CI](captures/tp4-t27-actions.png)
