# TP5 : l'interface Streamlit

Module « Développement et déploiement d'applications intelligentes » · Élèves ingénieurs · Durée indicative : **3 à 4 h** · Travail en binôme

Fil rouge : le dépôt `sentiment-app` (analyse de sentiment d'avis en français).

## 1. Contexte

Au TP3, l'API FastAPI expose le modèle TF-IDF + régression logistique du TP2 (`models/sentiment.joblib`). Elle se teste avec `curl`, ce qui exclut les utilisateurs non techniques. Dans ce TP, vous ajoutez une **interface web** qui parle à l'API, sans la modifier.

La séparation des responsabilités est le point à retenir :

| Couche | Rôle | Peut évoluer sans toucher aux autres |
|---|---|---|
| API (TP3) | Service validé, sans état | Oui, se redéploie seule |
| Client (`ui/client.py`) | Appels HTTP, gestion des erreurs | Oui |
| Interface (`ui/app.py`) | Présentation, ergonomie | Oui |

## 2. Objectifs mesurables

| # | Objectif | Preuve |
|---|---|---|
| O1 | Créer une interface web interactive. | Streamlit répond sur le port 8501. |
| O2 | Écrire un client HTTP qui appelle l'API. | Un avis saisi donne un verdict et une confiance. |
| O3 | Traduire les erreurs pour l'utilisateur. | « Texte refusé » et « API injoignable » s'affichent (T32). |
| O4 | Analyser des avis par lot. | Un CSV chargé donne un tableau téléchargeable (T33). |
| O5 | Garder la suite de tests verte. | `95 passed, 2 xfailed` (T28). |

## 3. Prérequis

- TP1 à TP4 terminés : dépôt `sentiment-app` avec l'API, `src/train.py` et la suite de tests de qualité (ruff, mypy, pytest).
- Python 3.10 ou plus, environnement virtuel actif.
- Le kit du TP5 : archive `tp5-interface-kit.zip`, qui contient `appliquer_tp5.py`.

## 4. Architecture

```
Utilisateur
   |
Streamlit (port 8501)
   |
ui/app.py       affichage, couleurs, tableau
   |
ui/client.py    appels HTTP, traduction des erreurs
   |
POST /predict   API FastAPI (port 8000)
   |
Verdict + confiance
```

## 5. Déroulement

Les commandes sont données pour PowerShell (Windows). Adaptez les chemins sous Linux ou macOS.

### T28 : installer le kit

```powershell
cd C:\IA-DEV\sentiment-app
Expand-Archive "$HOME\Downloads\tp5-interface-kit.zip" -DestinationPath C:\IA-DEV -Force
python C:\IA-DEV\tp5-interface\appliquer_tp5.py C:\IA-DEV\sentiment-app
python src/train.py
python -m pytest -q
```

| Commande | Rôle |
|---|---|
| `Expand-Archive ...` | Décompresse le kit à côté du dépôt. |
| `appliquer_tp5.py <dépôt>` | Dépose les fichiers de l'interface dans le dépôt, sans écraser un fichier existant. |
| `python src/train.py` | Réentraîne le modèle et régénère `models/sentiment.joblib`. |
| `python -m pytest -q` | Lance toute la suite de tests. |

**Attendu** : `95 passed, 2 xfailed`.

- [ ] **Contrôle T28**

### T29 : lancer l'API et l'interface

Ouvrez **deux terminaux** dans le dépôt, environnement virtuel actif.

Terminal 1 (API) :

```powershell
uvicorn api.main:app --reload
```

Terminal 2 (interface) :

```powershell
streamlit run ui/app.py
```

**Attendu** dans le navigateur (port 8501) : le titre « Analyse de sentiment des avis » et le message **« API prête : tfidf-logreg (TP2, models/sentiment.joblib) »**.

- [ ] **Contrôle T29**

### T30 : un avis positif et un avis négatif

| Texte saisi | Résultat attendu (ordre de grandeur) |
|---|---|
| `Livraison rapide, produit conforme, très satisfait` | Avis positif, environ 78 % |
| `Produit cassé et service injoignable, à fuir` | Avis négatif, environ 75 % |

Les pourcentages varient selon l'entraînement : seul le **sens** du verdict est à contrôler.

- [ ] **Contrôle T30**

### T31 : l'abstention

Saisissez un texte sans sens : `xqzvb wlkptr grombu`.

**Attendu** : « Je ne sais pas », avec une confiance voisine de 52 %. Le modèle s'abstient quand sa confiance est trop faible, au lieu de forcer un verdict.

- [ ] **Contrôle T31**

### T32 : les erreurs

| Action | Message attendu |
|---|---|
| Saisir trois espaces | « Texte refusé » (l'API rejette un texte vide) |
| Arrêter l'API (Ctrl+C dans le terminal 1), puis analyser un avis | « API injoignable » |

L'utilisateur ne voit jamais une trace d'erreur Python : c'est le rôle de `ui/client.py`. Relancez l'API ensuite.

- [ ] **Contrôle T32**

### T33 : analyse par lot

Dans l'interface, chargez `data/avis_exemple.csv` (colonne `text` obligatoire).

**Attendu** : un tableau (texte, verdict, score) et un bouton de **téléchargement** des résultats en CSV.

- [ ] **Contrôle T33**

### T34 : versionner et rendre compte

```powershell
notepad docs\semaine5.md
git add -A
git commit -m "Semaine 5 : interface Streamlit"
git push
```

Dans `docs/semaine5.md`, rédigez : l'architecture (schéma ci-dessus en vos mots), les cas testés en T30 à T33 avec vos résultats réels, les difficultés rencontrées, la répartition du travail du binôme.

- [ ] **Contrôle T34**

## 6. Dépannage

| Symptôme | Cause probable | Action |
|---|---|---|
| « API injoignable » alors que l'API tourne | Mauvais port ou terminal 1 arrêté | Vérifier que `uvicorn` écoute sur le port 8000 |
| `streamlit` : commande introuvable | Environnement virtuel inactif | `.venv\Scripts\Activate.ps1`, puis `pip install streamlit` |
| `pytest` ne donne pas `95 passed, 2 xfailed` | Modèle absent ou périmé | Relancer `python src/train.py` |
| Verdict surprenant sur un avis de commerce | Modèle entraîné sur des critiques de films (Allociné) : décalage de domaine | Voir le TP2, c'est un point pédagogique, pas un bogue |

## 7. À rendre

1. Le dépôt poussé avec `ui/app.py`, `ui/client.py` et `data/avis_exemple.csv`.
2. `docs/semaine5.md` complété.
3. La sortie de `python -m pytest -q`.
