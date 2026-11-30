# sentiment-app : TP 5, MLflow et DVC

Projet fil rouge du cours « Développement et déploiement d'applications intelligentes ». Il entraîne un classifieur de sentiments en français (positif, neutre, négatif), suit ses expériences avec MLflow, versionne ses données et son pipeline avec DVC, puis promeut le meilleur modèle dans le registre MLflow.

## Rendu

- [Formulaire officiel du TP5 complété (PDF)](docs/TP5_Lamzouri_Ishak_G3.pdf) et [source LaTeX](docs/TP5_Lamzouri_Ishak_G3.tex).
- [Compte rendu du binôme](COMPTE_RENDU.md), [déroulé avec les sorties](TP5_complet.md) et [captures MLflow](docs/captures/).

Le CSV de démonstration est déterministe. Pour repartir d’un clone sans accès au stockage DVC local du binôme, lancer `python src/make_demo.py`, puis `dvc repro` depuis ce dossier avec l’environnement et l’URI MLflow configurés.

Pour afficher les essais DVC du rendu et leur référence Git depuis un clone, récupérer les références d’expériences, puis comparer leurs métriques. Les scores pour `ngram_max` de 1, 2 et 3 sont respectivement 0,8445, 0,8368 et 0,7693. Les fins de ligne de `src/train.py` ont été normalisées lors du rejeu. DVC affiche donc une empreinte de fichier différente pour les deux essais.

~~~powershell
git fetch origin "refs/exps/8e/8eb8bf9a4572df7576440ec0a25c1fce1f49c6/*:refs/exps/8e/8eb8bf9a4572df7576440ec0a25c1fce1f49c6/*"
dvc exp show --only-changed --hide-workspace --rev 8e8eb8b
~~~

## Structure

```
sentiment-app/
├── src/
│   ├── make_demo.py     # génère le jeu de démonstration (290 avis)
│   ├── prepare.py       # nettoyage, déduplication, découpage train/test
│   ├── train.py         # entraînement TF-IDF + régression logistique, suivi MLflow
│   ├── promote.py       # promotion du meilleur run dans le registre (alias champion)
│   └── predict.py       # prédiction avec le modèle local ou le registre
├── tests/               # suite pytest (30 tests)
├── dvc.yaml             # pipeline : étapes prepare puis train
├── MLproject            # point d'entrée MLflow Projects (section 10)
├── python_env.yaml      # environnement pour mlflow run
├── params.yaml          # paramètres versionnés, lus par DVC et par les scripts
├── requirements.txt
└── .gitignore
```

Le modèle, les données préparées, les artefacts `mlruns/`, la base `mlflow.db` et le cache DVC sont générés localement. Git suit la métrique de référence dans `models/metrics.json`.

## 1. Installation

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

Définir la base de suivi MLflow. Sans cette variable, MLflow écrit dans le dossier `mlruns/` au lieu de `mlflow.db`, et les commandes des sections suivantes ne retrouvent pas les runs :

```bash
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db    # PowerShell : $env:MLFLOW_TRACKING_URI="sqlite:///mlflow.db"
```

Vérifier les versions installées :

```bash
python -c "import mlflow, dvc, sklearn; print(mlflow.__version__, sklearn.__version__)"
dvc --version
```

Le fichier `requirements.txt` impose `mlflow>=3.1,<4`. Les sorties ci-dessous ont été obtenues avec MLflow 3.18 et DVC 3.67.

## 2. Initialiser Git et DVC

DVC s'appuie sur Git. Le dépôt doit donc exister avant `dvc init`.

```bash
git init
git add .
git commit -m "Projet initial"
dvc init
git add .dvc .dvcignore
git commit -m "Initialisation de DVC"
```

**Piège à éviter.** Si le CSV est déjà suivi par Git, `dvc add` refuse de le prendre en charge. Dans ce cas, retirer le fichier de Git avant l'ajout :

```bash
git rm --cached data/demo_reviews.csv
git commit -m "Retirer le CSV de Git"
```

## 3. Générer les données et suivre le fichier avec DVC

```bash
python src/make_demo.py
```

Sortie attendue :

```
290 avis écrits dans /chemin/vers/sentiment-app/data/demo_reviews.csv
```

Le script produit toujours les mêmes 290 avis, grâce à la graine fixée dans `make_demo.py`. Les classes sont réparties ainsi : 155 neutre, 69 negatif et 66 positif. Les avis neutres comprennent les avis « mixtes », qui contiennent un éloge et une critique.

Ajouter le fichier à DVC, puis le versionner dans Git :

```bash
dvc add data/demo_reviews.csv
git add data/demo_reviews.csv.dvc data/.gitignore
git commit -m "Données versionnées avec DVC"
```

`dvc add` crée le fichier `data/demo_reviews.csv.dvc`, qui contient l'empreinte (hash) des données. Git suit ce petit fichier, et le CSV lui-même reste hors de Git.

Configurer un stockage distant local, puis y envoyer les données :

```bash
dvc remote add -d monstockage /tmp/dvc-remote
dvc push
```

Sortie attendue de `dvc push` : `5 files pushed` lors de la première exécution.

Le stockage distant est un dossier local ici. Dans un vrai projet, ce serait un bucket S3, un serveur SSH ou Google Drive.

## 4. Lancer le pipeline

```bash
dvc repro
```

DVC exécute les étapes dans l'ordre déduit du graphe, en ne relançant que ce qui a changé :

1. `prepare` : `python src/prepare.py data/demo_reviews.csv`, qui écrit `data/prepared/`.
2. `train` : `python src/train.py`, qui écrit `models/sentiment.joblib` et `models/metrics.json`, et enregistre le run dans MLflow.

Sortie attendue pour `train` :

```
F1 macro (test) : 0.8368 | run MLflow : <identifiant du run>
```

Le début de la sortie montre aussi le découpage : `train : 217 avis, test : 73 avis`. L'identifiant du run change à chaque exécution.

Vérifier le graphe et les métriques :

```bash
dvc dag
dvc metrics show
```

`dvc metrics show` affiche `models/metrics.json` avec `f1_macro = 0.8368`.

Relancer sans rien changer :

```bash
dvc repro
```

Sortie attendue : `Data and pipelines are up to date.` DVC ne recalcule rien, car aucune dépendance n'a changé.

## 5. Suivre les expériences

Le fichier `params.yaml` contient les paramètres :

```yaml
prepare:
  seed: 42
  test_size: 0.25
train:
  seed: 42
  ngram_max: 2     # taille maximale des n-grammes
  min_df: 2        # fréquence minimale d'un terme
promote:
  model_name: sentiment
  alias: champion
  min_f1: 0.80     # seuil de promotion
  metric: f1_macro
```

Comparer les paramètres du dernier run à l'état précédent :

```bash
dvc params diff
```

Lancer une expérience sans modifier `params.yaml` à la main :

```bash
dvc exp run --set-param train.ngram_max=3
dvc exp show --only-changed
```

Sortie attendue : `F1 macro (test) : 0.7693`. Un trigramme dégrade le score sur ce jeu de données, car le vocabulaire devient trop épars pour 290 avis.

**Attention.** `dvc exp run` applique le résultat à l'espace de travail. Le fichier `params.yaml` contient alors `ngram_max: 3`. Pour revenir à la configuration de référence, restaurer le fichier depuis Git :

```bash
git checkout params.yaml
```

Pour comparer les trois configurations dans MLflow, ouvrir l'interface :

```bash
mlflow ui --backend-store-uri "$MLFLOW_TRACKING_URI"
```

Ou afficher les runs en ligne de commande :

```python
import mlflow
from mlflow import MlflowClient

mlflow.set_tracking_uri("sqlite:///mlflow.db")  # même base que MLFLOW_TRACKING_URI
experience = MlflowClient().get_experiment_by_name("sentiment-app")
for run in MlflowClient().search_runs([experience.experiment_id]):
    print(run.info.run_name, run.data.params["ngram_range"], round(run.data.metrics["f1_macro"], 4))
```

Sortie attendue, à l'ordre près :

```
tfidf-logreg-ngram3 1-3 0.7693
tfidf-logreg-ngram2 1-2 0.8368
tfidf-logreg-ngram1 1-1 0.8445
```

Les trois valeurs ont été mesurées avec les mêmes données et la même graine. Le modèle à un seul mot (n=1) obtient le meilleur score sur ce petit jeu, mais le n-gramme plus long reste utile sur des données réelles. Le seuil de 0.80 est une proposition à valider, pas une vérité générale.

## 6. Promouvoir le meilleur modèle

```bash
python src/promote.py
```

Le script cherche le run terminé qui a le meilleur `f1_macro`. S'il atteint le seuil `promote.min_f1`, il l'enregistre dans le registre MLflow et lui attribue l'alias `champion`.

Sortie attendue :

```
Promu : version 1 (F1 0.8368, run <identifiant>)
```

Pendant l'enregistrement, MLflow affiche l'avertissement suivant. Il est attendu avec MLflow 3, car le modèle est un modèle journalisé et non un artefact du run. L'enregistrement réussit malgré tout :

```
Run with id ... has no artifacts at artifact path 'model', registering model based on models:/m-... instead
```

Le code de retour vaut `0` en cas de succès et `1` en cas de refus. Pour le vérifier, lancer la promotion avec un seuil trop élevé (`min_f1: 0.85` dans `params.yaml`) :

```
Refusé : F1 0.8368 < seuil 0.85 (run <identifiant>)
```

Le code de retour vaut alors `1`. Restaurer le seuil ensuite.

## 7. Prédire

```bash
python src/predict.py "Le film est excellent, je recommande." "Le service est décevant."
```

Sortie attendue :

```
positif	Le film est excellent, je recommande.
neutre	Le service est décevant.
```

La seconde prédiction est une limite à expliquer aux étudiants. Sur les 217 avis d'entraînement, 116 sont neutres : c'est la classe la plus fréquente. Une phrase négative courte tombe donc souvent dans cette classe, même si le mot « décevant » a été vu pendant l'entraînement. La probabilité du négatif reste supérieure à celle du positif, ce que vérifie le test `test_avis_negatif_donne_plus_de_poids_au_negatif_qu_au_positif`.

Pour prédire avec le modèle servi par le registre :

```bash
python src/predict.py --registre "Le film est excellent, je recommande."
```

## 8. Tests

```bash
pytest -q
```

Sortie attendue : `30 passed`.

| Fichier | Ce qu'il vérifie |
|---|---|
| `test_make_demo.py` | 290 avis, labels autorisés, avis uniques, reproductibilité |
| `test_prepare.py` | nettoyage, retrait des doublons et des vides, découpage stratifié sans recouvrement |
| `test_train.py` | F1 dans [0, 1], effet de `ngram_max` sur le vocabulaire, fichiers de sortie |
| `test_mlflow_tracking.py` | run terminé, paramètres, métrique, artefact `metrics.json`, modèle rechargeable |
| `test_promote.py` | promotion acceptée (alias posé), refus sous le seuil (pas d'alias) |
| `test_predict.py` | une étiquette par avis, orientation des probabilités |
| `test_pipeline_files.py` | cohérence entre `dvc.yaml`, `params.yaml`, `MLproject`, `python_env.yaml` et les scripts |

Les tests de MLflow et de promotion utilisent une base SQLite temporaire. Ils ne modifient donc ni `mlflow.db` ni le registre du projet.

## 9. Vérifier le pipeline de bout en bout

Une fois la configuration de référence restaurée, la séquence complète est :

```bash
python src/make_demo.py
dvc repro
pytest -q
python src/promote.py
python src/predict.py "Le film est excellent, je recommande."
```

## 10. Bonus : lancer le projet avec MLflow Projects

Le fichier `MLproject` décrit un point d'entrée `train` avec le paramètre `ngram_max`. Il permet de lancer l'entraînement avec `mlflow run`, sans connaître la commande Python exacte :

```bash
dvc repro                                  # prépare data/prepared, requis avant l'entraînement
mlflow run . -e train -P ngram_max=3 --experiment-name sentiment-app --env-manager local
```

Sortie attendue : `F1 macro (test) : 0.7693 | run MLflow : <identifiant>`.

Points à retenir :

- `--experiment-name sentiment-app` est nécessaire. Sans cette option, le run part dans l'expérience `Default`.
- `--env-manager local` utilise l'environnement courant. Sans cette option, MLflow crée un environnement isolé à partir de `python_env.yaml`.
- Le nom du run est généré par MLflow (par exemple `legendary-chimp-91`). Le nom `tfidf-logreg-ngram{n}` n'est donné que par `python src/train.py`.
- La valeur par défaut de `ngram_max` dans `MLproject` doit rester égale à `params.yaml` : le test `test_mlproject_default_coherent_avec_params` le vérifie.

## Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `dvc add` refuse le fichier | le CSV est déjà suivi par Git | `git rm --cached data/demo_reviews.csv`, puis `dvc add` |
| `dvc repro` ne fait rien | aucune dépendance n'a changé | normal ; modifier `params.yaml` pour forcer un recalcul |
| `ValueError: least populated classes ... only 1 member` | une classe n'a qu'un avis après nettoyage | vérifier le jeu de données |
| `Refusé : F1 ... < seuil` | le modèle est sous `promote.min_f1` | améliorer le modèle ou justifier le seuil |
| `dvc exp run` a changé `params.yaml` | comportement attendu de DVC | `git checkout params.yaml` |
| `No module named 'src'` | script lancé depuis un mauvais dossier | lancer les commandes depuis la racine du projet |
