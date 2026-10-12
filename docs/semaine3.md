# Bilan Semaine 3 : Interface Streamlit, Seuil d'Incertitude et Arbitrage Opérationnel

**Module :** Développement et déploiement d'applications intelligentes  
**Auteurs :** Lamzouri Ishak (`@inazuma2004`) & Amrani Ismail (`@Amaranix`)  
**Fichiers associés :** `ui/app.py`, `ui/helpers.py`, `tests/test_ui.py`

---

## 1. Contexte & Objectifs de la Séance

L'objectif de la semaine 3 est de rendre le modèle de sentiment (entraîné en semaine 2) directement utilisable par une équipe relation client qui n'utilisera jamais de terminal ni de code Python.

Cette interface de démonstration interactive repose sur **Streamlit**, tout en appliquant une règle de conception logicielle primordiale : **la séparation stricte entre la logique métier et l'interface utilisateur**.
- La logique d'inférence pure, le calcul des seuils et les résumés statistiques sont isolés dans `ui/helpers.py`.
- Le rendu graphique et les widgets sont gérés dans `ui/app.py`.
- Cette séparation permet de tester automatiquement l'ensemble des fonctions (`pytest tests/test_ui.py`) **sans avoir besoin de démarrer le serveur Streamlit**, garantissant l'intégration dans la chaîne CI/CD.

---

## 2. Définition et Choix du Seuil d'Incertitude

Dans une approche de classification naïve, un modèle binaire attribue l'étiquette dont la probabilité dépasse 50 % ($p > 0.50$). Cependant, une probabilité de 51 % reflète une hésitation critique du modèle qui ne doit pas être traitée avec le même niveau de certitude qu'une prédiction à 95 %.

Pour formaliser ce comportement, nous avons introduit dans `ui/helpers.py` la constante :
```python
SEUIL_INCERTITUDE = 0.60  # En dessous de 60%, affichage du statut « à vérifier »
```

### Règle d'arbitrage algorithmique :
Pour chaque texte d'avis analysé, la fonction `classer(texte, predicteur)` calcule le score de confiance maximal :
$$score = \max\big(P(\text{positif}), P(\text{négatif})\big)$$
- Si $score \ge 0.60$ : Le verdict confirme la classe prédite (`positive` ou `negative`).
- Si $score < 0.60$ : L'avis est marqué avec le statut **« à vérifier »**, signalant qu'une intervention humaine est requise.

---

## 3. Étude Quantitative de l'Impact du Seuil

Nous avons mesuré l'effet de la variation de ce seuil sur le jeu de test de démonstration (58 avis de test, dont une forte proportion d'avis mitigés) :

| Seuil testé | Avis « à vérifier » (sur 58) | % du flux envoyé aux conseillers | % du flux automatisé | Analyse opérationnelle |
| :---: | :---: | :---: | :---: | :--- |
| **0,50** | 0 avis | **0,0 %** | 100,0 % | **Décision aveugle :** Le modèle tranche toujours, avec un risque maximal de classer à tort un client furieux en positif. |
| **0,55** | 11 avis | **19,0 %** | 81,0 % | Filtrage insuffisant des formulations ambiguës. |
| **0,60 (Retenu)** | **22 avis** | **37,9 %** | **62,1 %** | **Compromis optimal :** Les avis francs sont automatisés immédiatement, les avis suspects sont sécurisés. |
| **0,70** | 42 avis | **72,4 %** | 27,6 % | Seuil trop conservateur : surcharge excessive de travail pour l'équipe support. |
| **0,75** | 47 avis | **81,0 %** | 19,0 % | Plus des 4/5 du flux renvoyés aux humains, l'automatisation perd sa valeur ajoutée. |
| **0,80** | 51 avis | **87,9 %** | 12,1 % | Quasi-totalité des avis renvoyée en revue manuelle. |

---

## 4. Justification Métier pour l'Équipe Relation Client

Le seuil de **0,60** matérialise l'arbitrage parfait entre **productivité opérationnelle** et **qualité de l'expérience client** :

1. **Désengorgement massif sans risque :**  
   Pour 62,1 % des avis (les messages clairement positifs comme *« Livraison ultra rapide, parfait »* ou clairement négatifs comme *« Produit défectueux et service client injoignable »*), le modèle dépasse largement 60 % de certitude. Ces avis sont traités instantanément sans mobilisation d'agents humains.
2. **Sécurisation des clients insatisfaits (Critère d du cadrage) :**  
   Dans la fiche de cadrage du Cas 3, le critère *(d)* stipule que la conséquence d'une erreur doit être encadrée par une validation humaine. Les avis mitigés (ex. *« Produit cassé sur le papier, mais finalement... »*) oscillent entre 51 % et 59 % de probabilité. En les marquant **« à vérifier »**, ils sont regroupés dans une file d'attente dédiée où un conseiller peut statuer en quelques secondes.
3. **Boucle d'amélioration continue (Active Learning) :**  
   Les avis identifiés comme « à vérifier » constituent le jeu de données le plus riche pour les réentraînements futurs du modèle. Ils représentent la zone frontière de décision et permettront d'affiner les hyperparamètres ou d'orienter le passage futur vers des embeddings sémantiques.

---

## 5. Fonctionnalités Déployées dans l'Interface

L'application Streamlit accessible sur `http://localhost:8501` met à disposition :
- **Onglet « Données » :** Visualisation et statistiques de répartition des classes d'avis.
- **Onglet « Performance & Matrice de confusion » :** Consultation des métriques réelles ($F_1 = 0{,}9205$, Rappel $= 0{,}9113$) et de la matrice de confusion interactive.
- **Onglet « Prédiction » :**
  - *Mode unitaire :* Saisie en direct avec jauge de confiance et alerte visuelle (rouge pour négatif, vert pour positif, orange pour « à vérifier »).
  - *Mode par lot :* Téléversement de CSV, calcul automatique de la part de négatifs, tri plaçant les avis critiques en tête de liste, et bouton d'export des résultats enrichis.
