# Semaine 3 : l'API, notes du binôme

> Deux questions, quelques phrases chacune. Répondez avec ce que vous avez observé, pas avec le cours.

## 1. Pourquoi l'API refuse-t-elle de démarrer sans `models/sentiment.joblib`, plutôt que de démarrer et de répondre 503 ?

### Ce que nous avons observé lors des tests et des manipulations (T20) :
- Dans `tests/test_integration.py::test_modele_absent_refuse_de_demarrer`, nous avons simulé la suppression du fichier `.joblib`. Le gestionnaire de cycle de vie (`@asynccontextmanager lifespan(app)` dans `api/main.py`) appelle immédiatement `load_model()` à l'initialisation. L'interpréteur lève immédiatement l'exception concrète :
  ```text
  FileNotFoundError: [Errno 2] No such file or directory: '.../models/sentiment.joblib'
  ```
  Le serveur Uvicorn / TestClient refuse purement et simplement de démarrer et crashe instantanément avec un code de sortie non nul.
- À l'inverse, dans `test_modele_non_charge_repond_503`, si l'API est déjà démarrée mais que `app.state.classifier` est artificiellement mis à `None`, le serveur continue de tourner et renvoie :
  ```json
  {"detail": "Modèle non chargé"}  // Statut HTTP 503 Service Unavailable
  ```

### Pourquoi le refus de démarrer est le bon choix technique :
1. **Détection immédiate par l'orchestrateur (Docker / Kubernetes) :** Si l'API démarrait sans modèle en renvoyant 503, le conteneur serait considéré comme vivant par le système d'exploitation hôte, inséré dans la rotation du load balancer et recevrait des requêtes client qui échoueraient toutes. En plantant dès le démarrage (*Fail Fast*), le conteneur entre en état `CrashLoopBackOff` : l'orchestrateur bloque le déploiement et alerte immédiatement l'équipe.
2. **Sémantique du code 503 :** Le statut 503 (*Service Unavailable*) indique une indisponibilité **temporaire** (ex: surcharge brève, CPU à 100 %). L'absence du fichier modèle sur le disque est un problème permanent de déploiement qui ne se résoudra jamais tout seul sans intervention (`python src/train.py`). C'est une erreur de configuration fatale, pas une panne passagère.

---

## 2. Un texte vide est refusé deux fois : par Pydantic, puis par `predict()`. Est-ce redondant ?

### Ce que nous avons observé lors des tests (T18) :
- **Au niveau HTTP (Pydantic / FastAPI) :** Lorsqu'on soumet une requête POST avec un corps vide `{"text": ""}` ou des espaces `{"text": "   "}`, Pydantic intercepte la requête avant même qu'elle n'atteigne le code de notre fonction. L'API renvoie un statut HTTP **422 Unprocessable Entity** avec la structure de validation JSON exacte :
  ```json
  {
    "detail": [
      {
        "type": "string_too_short",
        "loc": ["body", "text"],
        "msg": "String should have at least 1 character",
        "input": "",
        "ctx": {"min_length": 1}
      }
    ]
  }
  ```
- **Au niveau de la bibliothèque métier (`src/predict.py`) :** Si un script Python (comme `evaluate.py` ou un notebook) appelle directement `predict("")` sans passer par l'API réseau, la fonction lève l'exception :
  ```text
  ValueError: Le texte d'entrée ne peut pas être vide.
  ```

### Pourquoi cette double vérification est nécessaire :
Cette apparente redondance applique le principe fondamental de **défense en profondeur** et de **découplage logiciel** :
1. **Autonomie de la logique métier :** `predict.py` a été développé au TP2 avant même que l'API n'existe. Il doit pouvoir être importé et réutilisé dans des scripts CLI, des pipelines batch ou des tests sans dépendre de FastAPI ni de Pydantic. Il a donc le devoir d'imposer ses propres préconditions.
2. **Protection de la frontière d'entrée :** Pydantic agit comme un pare-feu en amont. En rejetant les requêtes invalides dès la couche réseau, il évite des calculs matriciels inutiles dans le modèle ML et garantit un format d'erreur standardisé pour les développeurs frontend.
