# Semaine 3 : l'API, notes du binôme

> Deux questions, quelques phrases chacune. Répondez avec ce que vous avez observé, pas avec le cours.

## 1. Pourquoi l'API refuse-t-elle de démarrer sans `models/sentiment.joblib`, plutôt que de démarrer et de répondre 503 ?

Lors du contrôle **T20** (`test_modele_absent_refuse_de_demarrer`), nous avons observé que le chargement du modèle est effectué dans le cycle de vie `lifespan` de FastAPI (`api/main.py`). Si `models/sentiment.joblib` est manquant sur le disque, l'application lève une exception fatale et interrompt immédiatement son démarrage (*Fail Fast*).

Ce comportement est fondamentalement supérieur à un démarrage silencieux qui répondrait 503 pour deux raisons opérationnelles :

1. **Détection par l'orchestrateur de conteneurs (Kubernetes / Docker) :** Si l'application démarrait en renvoyant 503, les sondes de démarrage (`liveness/readiness probes`) ou l'équilibreur de charge pourraient considérer le conteneur actif et lui router du trafic utilisateur qui échouerait systématiquement. En refusant de démarrer (code de sortie non nul), l'orchestrateur détecte immédiatement l'anomalie, bloque le déploiement de la version défaillante et alerte l'équipe d'exploitation.
2. **La sémantique HTTP du 503 :** Le statut HTTP 503 (*Service Unavailable*) indique une indisponibilité **temporaire** (surcharge de requêtes, pic d'activité ou maintenance brève). L'absence du modèle sérialisé n'est pas un état transitoire : tant qu'un réentraînement (`python src/train.py`) n'a pas été exécuté, l'API est incapable d'assurer sa fonction première. Il s'agit d'une erreur de configuration fatale à bloquer au démarrage, non d'une panne passagère.

---

## 2. Un texte vide est refusé deux fois : par Pydantic, puis par `predict()`. Est-ce redondant ?

Lors du contrôle **T18** (`test_predict_texte_vide_422`), nous avons constaté qu'un texte vide ou composé d'espaces est bloqué à la fois par le schéma Pydantic (`api/schemas.py`) qui renvoie une erreur HTTP 422, et par la fonction métier `predict(texte)` (`src/predict.py`) qui lève une `ValueError`.

Cette double vérification n'est pas une redondance inutile, mais l'application rigoureuse du principe de **défense en profondeur** et du **découplage logiciel** :

1. **Découplage et réutilisabilité du composant ML :** La fonction `predict()` dans `src/` est un module Python indépendant. Elle doit pouvoir être appelée en dehors de FastAPI (dans des scripts CLI, des jobs d'évaluation batch, des notebooks Colab ou des tests unitaires) sans dépendre de Pydantic. Elle a donc la responsabilité d'imposer ses propres préconditions pour garantir son intégrité mathématique.
2. **Protection de la frontière réseau :** Pydantic filtre la requête dès la couche de sérialisation HTTP, avant même que les mécanismes d'inférence ne soient sollicités. Cela évite d'engager des ressources CPU inutiles et standardise la structure JSON des messages d'erreur renvoyés aux clients de l'API.
