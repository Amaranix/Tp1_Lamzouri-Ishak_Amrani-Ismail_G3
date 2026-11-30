# Semaine 3 : l'API, notes du binôme

## 1. Pourquoi l'API refuse-t-elle de démarrer sans `models/sentiment.joblib`, plutôt que de démarrer et de répondre 503 ?

Au contrôle T20, après avoir déplacé le modèle, Uvicorn a affiché `FileNotFoundError` puis `Application startup failed. Exiting.`. Le modèle est indispensable à la prédiction. Le chargement au démarrage signale immédiatement qu’il faut relancer l’entraînement ou restaurer l’artefact, et un déploiement peut écarter cette instance avant de lui envoyer des requêtes. [Capture du T20](captures/tp3-t20-sans-modele.png)

## 2. Un texte vide est refusé deux fois : par Pydantic, puis par `predict()`. Est-ce redondant ?

Au contrôle T18, `{"text": ""}`, `{}` et `{"text": 42}` ont reçu un HTTP 422 avec un détail sur le champ `text`. Pydantic fait respecter le contrat HTTP avant l’appel au modèle. La garde de `predict()` protège aussi les appels directs, notamment depuis la CLI, qui passent en dehors de Pydantic. Elle vérifie le texte après retrait des blancs. [Capture du T18](captures/tp3-t18-refus.png)
