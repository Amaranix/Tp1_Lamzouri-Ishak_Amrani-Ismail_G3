# sentiment-app : Plateforme d'Analyse de Sentiment (TP1 · TP2 · TP3)

Application fil rouge du cours *Développement et déploiement d'applications intelligentes*.  
Ce dépôt retrace l'ensemble des travaux réalisés de la semaine 1 à la semaine 3, du cadrage métier et de l'architecture logicielle, jusqu'au modèle de Machine Learning et son interface de déploiement interactive Streamlit.

---

## 👥 Membres du binôme & Traçabilité des rôles

| Rôle | Nom & Prénom | Identifiant GitHub | Responsabilités & Réalisations (Semaines 1 à 3) |
| :--- | :--- | :--- | :--- |
| **Membre A** | **Lamzouri Ishak** | [@inazuma2004](https://github.com/inazuma2004) | • Initialisation du dépôt Git & configuration de l'environnement virtuel (.venv)<br>• Cadrage métier : Cas 1 (Ordonnances - Règles métier) & Cas 2 (Règlement - RAG)<br>• Intégration du Kit TP2 (`train.py`, `evaluate.py`, `predict.py`)<br>• Entraînement du modèle de production sur Allociné (20 000 avis, $F_1 = 0,9205$)<br>• Analyse des erreurs sur les avis mitigés (`docs/semaine2.md`) |
| **Membre B** | **Amrani Ismail** | [@Amaranix](https://github.com/Amaranix) | • Cadrage métier : Cas 3 (Priorisation des avis négatifs - Machine Learning)<br>• Génération des dépendances et recette des tests d'intégration<br>• Intégration du Kit TP3 Streamlit (`ui/app.py`, `ui/helpers.py`, `tests/test_ui.py`)<br>• Analyse et calibrage du seuil d'incertitude opérationnel (`docs/semaine3.md`)<br>• Validation de l'ensemble des 45 tests automatisés et co-rédaction du compte rendu |

---

## 🚀 Parcours Chronologique du Projet (Semaines 1, 2 et 3)

### 📌 Semaine 1 : Cadrage Métier & Hygiène Logicielle (TP1)
- **Objectif :** Choisir l'approche technique adaptée pour 3 besoins métier et construire un dépôt reproductible.
- **Livrables :**
  - Fiches de cadrage argumentées selon la grille d'évaluation : [docs/cadrage/cas1-pharmacie.md](docs/cadrage/cas1-pharmacie.md) (*Règles métier*), [docs/cadrage/cas2-reglement.md](docs/cadrage/cas2-reglement.md) (*RAG*), et [docs/cadrage/cas3-avis-negatifs.md](docs/cadrage/cas3-avis-negatifs.md) (*Machine Learning*).
  - Politique stricte de versionnement Git via `.gitignore` (isolation totale de `.venv/` et des artefacts temporaires).
  - Contrôles T0 à T7 validés (38 tests passés au vert dès la première séance).

### 📌 Semaine 2 : Modèle de Sentiment, Entraînement & Évaluation (TP2)
- **Objectif :** Construire un pipeline scikit-learn reproductible (`TfidfVectorizer` + `LogisticRegression`), évaluer les performances et analyser la cause structurelle des erreurs.
- **Règles MLOps appliquées :**
  - Découpage stratifié `train_test_split` (80% / 20%) **avant** toute vectorisation pour bannir toute fuite de données (*data leakage*).
  - `models/metrics.json` est **versionné dans Git** (contrat de performance léger audité par la CI).
  - `models/sentiment.joblib` n'est **jamais versionné** (artefact binaire lourd exclu par le `.gitignore`, régénérable par commande).
- **Livrables :**
  - Modèle entraîné sur 20 000 avis Allociné : **$F_1$ Macro = 0,9205** (seuil exigé : 0,85), **Exactitude = 92,05%**, **Rappel négatif = 91,13%**.
  - Bilan d'analyse des erreurs sur les avis mitigés : [docs/semaine2.md](docs/semaine2.md).
  - 42 tests validés.

### 📌 Semaine 3 : Interface Interactive Streamlit & Gestion de l'Incertitude (TP3)
- **Objectif :** Déployer une interface accessible aux équipes relation client sans réécrire la logique d'inférence.
- **Fonctionnalités :**
  - **Gestion de l'incertitude :** Implémentation du seuil à 60 % (`SEUIL_INCERTITUDE = 0.60`). Tout avis ambigu (score < 60%) est automatiquement marqué **« à vérifier »** pour arbitrage humain.
  - **4 onglets complets dans l'interface :** Données, Performance & Matrice de confusion, Prédiction unitaire/lot, et Cadrage.
- **Livrables :**
  - Application Streamlit [ui/app.py](ui/app.py) et module testable [ui/helpers.py](ui/helpers.py).
  - Bilan du seuil d'incertitude : [docs/semaine3.md](docs/semaine3.md).
  - Suite de tests complète validée : **45 passed**.

---

## 📄 Les Comptes Rendus Officiels

Tous les livrables d'évaluation demandés par l'enseignant sont déposés dans le dossier `docs/` et figés par l'étiquette Git `compte-rendu` :

1. **Compte Rendu Global Markdown :** [docs/compte-rendu.md](docs/compte-rendu.md)  
   *Contient les 8 sections complètes, les analyses de matrice de confusion, l'arbitrage du seuil d'incertitude et les captures d'écran.*
2. **Compte Rendu Global LaTeX :** [docs/compte-rendu.tex](docs/compte-rendu.tex)  
   *Document LaTeX structuré reprenant l'intégralité du compte rendu avec inclusion directe des figures haute résolution et des tableaux formatés.*
3. **Bilans intermédiaires :** [docs/semaine2.md](docs/semaine2.md) (Analyse des erreurs) et [docs/semaine3.md](docs/semaine3.md) (Seuil d'incertitude).
4. **Figures & Captures :** Stockées dans [docs/images/](docs/images/) (`matrice_confusion.png`, `interface_streamlit.png`, `interface_csv.png`).

---

## 🔄 Intégration Continue (CI / CD)

Le dépôt intègre un pipeline automatisé via **GitHub Actions** ([.github/workflows/ci.yml](.github/workflows/ci.yml)) déclenché à chaque `push` et sur chaque tag `compte-rendu` :
- **Vérification de l'historique collaboratif :** Exécute `test_git_history.py` pour valider les contributions des deux membres.
- **Exécution des tests de non-régression :** Vérifie que l'ensemble des **45 tests pytest** sont au vert.
- **Contrôle MLOps automatique :** Valide automatiquement que le fichier `models/metrics.json` respecte le contrat de performance ($F_1 \ge 0,85$) sans jamais avoir besoin de télécharger le modèle binaire.

---

## 🛠️ Guide d'Exécution Locale

### 1. Installation de l'environnement (3 commandes)
```bash
python -m venv .venv
# Sous Windows PowerShell :
.\.venv\Scripts\Activate.ps1
# Sous Linux / macOS :
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Lancer la suite de tests automatisés (45 tests)
```bash
pytest -q
```
*Résultat attendu : `45 passed`*

### 3. Entraîner et évaluer le modèle
```bash
# Générer les données de démonstration :
python src/make_demo.py

# Entraîner le modèle de production Allociné :
python src/train.py --allocine

# Évaluer le modèle et afficher la matrice de confusion :
python src/evaluate.py --allocine
```

### 4. Démarrer l'application Streamlit
```bash
streamlit run ui/app.py
```
*L'interface s'ouvre sur `http://localhost:8501`.*
