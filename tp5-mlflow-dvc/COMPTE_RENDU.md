# Compte rendu du TP 5 : MLflow et DVC sur sentiment-app

**Binôme :** Ishak Lamzouri, Ismail Amrani (groupe 3)
**Module :** Développement et déploiement d'applications intelligentes (A. Larhlimi)
**Séance :** 23/11/2026 · **Dépôt :** dossier `tp5-mlflow-dvc/` du dépôt des TP, branche `tp5-mlflow-dvc`

Ce compte rendu explique ce que nous avons fait, ce que nous avons observé et ce que nous avons dû
corriger pour que le TP fonctionne sur un poste Windows. Les réponses courtes aux questions sont dans
[`REPONSES.md`](REPONSES.md). Le déroulé du prof, complété par nos sorties réelles, est dans
[`TP5_complet.md`](TP5_complet.md).

---

## 1. Ce que le TP ajoute à sentiment-app

Jusqu'au TP 4, notre modèle était un fichier `models/sentiment.joblib` produit par un script. Nous ne
savions pas, deux semaines plus tard, avec quels réglages ni sur quelle version des données il avait été
entraîné. Le TP 5 apporte trois réponses :

| Problème | Outil | Ce qu'il garde |
|---|---|---|
| « Quel réglage a donné ce score ? » | **MLflow Tracking** | chaque entraînement est un *run* : paramètres, métrique, artefacts, modèle |
| « Quel modèle est en service ? » | **Registre MLflow** | des versions numérotées, et un alias `champion` pour la version servie |
| « Sur quelles données, avec quel code ? » | **DVC** | l'empreinte des données dans Git, les fichiers dans un stockage à part, et le pipeline qui relie données, code et sorties |

### Schéma d'ensemble

```mermaid
flowchart LR
    subgraph Git["Dépôt Git (GitHub)"]
        code["src/*.py, tests/"]
        conf["params.yaml, dvc.yaml, MLproject"]
        ptr["data/demo_reviews.csv.dvc<br/>(empreinte md5)"]
        lock["dvc.lock<br/>(empreintes des sorties)"]
        met["models/metrics.json"]
    end
    subgraph DVC["Stockage DVC"]
        cache[".dvc/cache (local)"]
        remote["/tmp/dvc-remote<br/>(dvc push / dvc pull)"]
    end
    subgraph MLflow["MLflow (mlflow.db + mlruns/)"]
        runs["Expérience sentiment-app<br/>runs : params, f1_macro, metrics.json"]
        reg["Registre : sentiment<br/>v1 + alias @champion"]
    end
    ptr -. désigne .-> cache
    cache <--> remote
    conf --> pipeline["dvc repro<br/>prepare → train"]
    pipeline --> runs
    pipeline --> lock
    runs -- "promote.py<br/>(F1 ≥ min_f1)" --> reg
    reg -- "models:/sentiment@champion" --> pred["predict.py --registre"]
```

Git ne contient que des fichiers petits et lisibles. Les données et les modèles sont ailleurs, mais
Git en garde l'empreinte : un commit suffit pour retrouver exactement l'état d'une expérience.

---

## 2. Environnement de travail

| Élément | Version de l'énoncé | Notre poste |
|---|---|---|
| Système | Linux ou macOS (commandes `bash`) | Windows 11, Git Bash |
| Python | 3.11 ou plus | 3.13.9 |
| MLflow | 3.x (au moins 3.1) | 3.18.0 |
| DVC | au moins 3.50 | 3.67.1 |
| scikit-learn | au moins 1.5 | 1.9.1 |

Malgré des versions plus récentes, **tous les chiffres de l'énoncé sont retrouvés au quatrième chiffre**
(0,8368, 0,8445, 0,7693, 0,8312, découpage 217/73). La graine fixée (42) dans `make_demo.py`,
`prepare.py` et `train.py` rend le TP reproductible d'une machine à l'autre.

Installation : le disque n'avait que 4,1 Go libres. MLflow et DVC tirent beaucoup de dépendances
(SQLAlchemy, Alembic, Flask, pyarrow, etc.), d'où `pip install --no-cache-dir -r requirements.txt` : pip
ne garde pas de copie des paquets téléchargés. L'installation a fait passer l'espace libre de
4,1 Go à 3,3 Go.

---

## 3. Déroulé et observations

### 3.1 Git et DVC dans un dépôt existant

Nous n'avons pas créé un nouveau dépôt : le TP 5 est un sous-dossier de notre dépôt des TP 1 à 4.
`dvc init` refuse alors de démarrer :

```
ERROR: failed to initiate DVC - ...\sous is not tracked by any supported SCM tool (e.g. Git).
Use `--no-scm` if you don't want to use any SCM or `--subdir` if initializing inside a subdirectory
of a parent SCM repository.
```

D'où **`dvc init --subdir`** : `.dvc/` est créé dans `tp5-mlflow-dvc/`, et DVC utilise le Git du dépôt
parent.

### 3.2 Données versionnées et stockage distant

`python src/make_demo.py` produit 290 avis. `dvc add data/demo_reviews.csv` crée le pointeur suivant :

```yaml
outs:
- md5: f6220b98a08c8f809f6780dc0ee85aa3
  size: 18230
  hash: md5
  path: demo_reviews.csv
```

Le CSV va dans `.dvc/cache/files/md5/f6/220b98…` et `data/.gitignore` empêche Git de le prendre. Nous ne
l'avons jamais commité dans Git : le piège de l'énoncé (`git rm --cached`) ne s'est donc pas présenté.

**Premier problème Windows : le chemin du stockage distant.** La commande de l'énoncé a écrit
dans `.dvc/config` :

```ini
['remote "monstockage"']
    url = C:/Users/hp/AppData/Local/Temp/dvc-remote
```

Git Bash (MSYS2) convertit tout argument qui ressemble à un chemin Unix (`/tmp/...`) avant de lancer un
programme Windows comme `dvc.exe`. Le chemin obtenu est propre à notre poste. Il contient le nom
d'utilisateur Windows et n'aurait fonctionné chez personne d'autre. Correction, avec un commit à part
pour garder la trace :

```bash
MSYS_NO_PATHCONV=1 dvc remote modify monstockage url /tmp/dvc-remote
```

```ini
['remote "monstockage"']
    url = /tmp/dvc-remote          # DVC, programme Windows, l'interprète comme C:\tmp\dvc-remote
```

Sous PowerShell, le problème n'existe pas, car PowerShell ne réécrit pas les arguments. En projet réel, le
stockage serait partagé (S3, SSH, dossier réseau). Ici c'est un dossier local, qui suffit à montrer
le mécanisme.

**Question 7, faite pour de vrai.** Après sauvegarde, nous avons supprimé `data/` et `.dvc/cache`.
`dvc pull` a échoué, car le dossier `data/` contenait aussi le pointeur `demo_reviews.csv.dvc`, qui
vient de Git. Il a fallu `git checkout -- data`, puis `dvc pull` (`1 file fetched and 1 file added`),
pour retrouver un fichier au MD5 identique à la sauvegarde. Cela montre la répartition des rôles : **Git
dit quoi récupérer, le stockage distant fournit le fichier**.

### 3.3 Le pipeline

```mermaid
flowchart TD
    csv["data/demo_reviews.csv.dvc"] --> prepare
    p1(["params : prepare.seed, prepare.test_size"]) -.-> prepare
    s1["src/prepare.py"] --> prepare
    prepare["prepare<br/>nettoie, dédoublonne, découpe 75/25 stratifié"] --> out1["data/prepared/<br/>train.csv (217), test.csv (73)"]
    out1 --> train
    s2["src/train.py"] --> train
    p2(["params : train.seed, train.ngram_max, train.min_df"]) -.-> train
    train["train<br/>TF-IDF + régression logistique<br/>+ run MLflow"] --> out2["models/sentiment.joblib (outs, cache DVC)"]
    train --> out3["models/metrics.json (metrics, cache: false)"]
```

C'est le schéma que donne `dvc dag --mermaid`, complété par les paramètres et les scripts.

| Action | Ce que DVC a relancé | Pourquoi |
|---|---|---|
| premier `dvc repro` | `prepare` puis `train` (49 s) | aucune sortie n'existait |
| second `dvc repro` | rien : `Data and pipelines are up to date.` | aucune empreinte n'a changé |
| `min_df: 3` | `train` seul, F1 0,8312 | `min_df` n'est déclaré que dans `train` |
| modification de `src/train.py` (exercice 1) | `train` seul | `src/train.py` n'est une dépendance que de `train` |

Le jeu de 290 avis devient 290 lignes après dédoublonnage (`make_demo` produit déjà des avis uniques).
Les classes sont déséquilibrées : en entraînement, 116 neutres, 52 négatifs et 49 positifs.

### 3.4 Les expériences

| n-gramme | Vocabulaire | F1 macro | Exactitude | Erreurs / 73 | Run MLflow |
|---|---:|---:|---:|---:|---|
| 1 | 65 | **0,8445** | 0,863 | 10 | `832c5c3ace0149448f860da18d07fea9` |
| 2 | 222 | 0,8368 | 0,849 | 11 | `c06d53804d5540dba5a3809240dcc7fc` |
| 3 | 472 | 0,7693 | 0,795 | 15 | `2ab11787feee437ebfe31ee744ceb8b9` |
| *naïf (toujours « neutre »)* | — | *0,2321* | *0,534* | *34* | — |

Plus de n-grammes, c'est plus de colonnes pour le même petit nombre d'avis : à n = 3, il y a deux fois plus
de termes que d'avis d'entraînement, et le modèle apprend des tournures exactes. L'écart entre 1 et 2 ne
tient qu'à **un** avis : sur 73 avis de test, ce n'est pas une différence fiable. Il faudrait une validation
croisée, ou le jeu Allociné, pour trancher.

Le détail du modèle de référence (n = 2) montre où il se trompe :

| Classe | Précision | Rappel | F1 | Avis |
|---|---:|---:|---:|---:|
| négatif | 1,000 | **0,647** | 0,786 | 17 |
| neutre | 0,818 | 0,923 | 0,867 | 39 |
| positif | 0,833 | 0,882 | 0,857 | 17 |

Quand il dit « négatif », il a toujours raison, mais il ne retrouve que 11 négatifs sur 17. Les autres
sont absorbés par la classe neutre, la plus nombreuse. C'est la limite de l'étape 7 (« Le service
est décevant » → neutre, avec 0,582 contre 0,334 pour négatif). Piste d'amélioration, non faite ici :
`class_weight="balanced"`, comme dans notre `train.py` des TP 1 à 4.

**Deux comportements de DVC que l'énoncé ne dit pas :**

1. **Le run cache.** Relancer `dvc exp run --set-param train.ngram_max=3` une seconde fois n'a pas réentraîné le
   modèle : DVC a reconnu des entrées déjà vues et restauré les sorties de son cache. Aucun run MLflow
   n'a donc été créé. DVC raisonne en empreintes de fichiers, MLflow en exécutions.
2. **`dvc exp show` affichait `!`** sur la ligne commitée. Le `.gitignore` fourni contient `models/` : la
   métrique n'est jamais commitée, et DVC ne peut pas lire la valeur de référence dans Git. Correction :

   ```gitignore
   models/*
   !models/metrics.json
   ```

   Il faut `models/*`, et non `models/` : Git ne permet pas de réinclure un fichier dans un dossier
   ignoré en entier. Après le commit, `dvc exp show` affiche bien la ligne de la branche à 0,8368 et la ligne
   `workspace` à 0,7693 (question 10).

Captures de l'interface MLflow : la comparaison des trois essais (`docs/captures/01-comparaison-essais.png`), le détail du run n = 1 avec ses
paramètres et sa métrique (`02-run-ngram1.png`), et le registre (`03-registre.png`).

![Comparaison des trois essais](docs/captures/01-comparaison-essais.png)

### 3.5 Promotion et registre

```mermaid
sequenceDiagram
    participant P as promote.py
    participant T as MLflow Tracking
    participant R as Registre
    participant C as predict.py --registre
    P->>T: search_runs(FINISHED, tri f1_macro décroissant, 1 résultat)
    T-->>P: run 832c5c3a, F1 0,8445
    alt F1 ≥ promote.min_f1 (0,80)
        P->>R: register_model → version 1
        P->>R: alias champion → version 1
        P-->>P: code de retour 0
    else F1 < seuil (essai à 0,85)
        P-->>P: « Refusé », code de retour 1 (rien d'enregistré)
    end
    C->>R: models:/sentiment@champion
    R-->>C: le modèle de la version désignée par l'alias
```

Le script a promu le run **n = 1** (0,8445) et non celui que cite l'énoncé (0,8368) : `promote.py` prend le
meilleur run de l'expérience, et après nos trois essais, c'est n = 1. Avec `min_f1 = 0.85`, refus et code 1 :
dans une CI, ce code arrête la chaîne avant le déploiement.

Avec MLflow 3, le modèle n'est plus un dossier `model/` dans les artefacts du run, mais un *logged model*
(`models:/m-ee2ba96cd19240c790797401e559d99b`). D'où l'avertissement « has no artifacts at artifact path
'model' » : MLflow enregistre à partir du logged model, et l'enregistrement réussit.

**Incohérence à connaître.** `predict.py` (modèle local) et `predict.py --registre` ne servent pas le même modèle :
le fichier local vient du pipeline (n = 2), le registre sert n = 1. Pour les aligner, il faudrait soit
commiter `ngram_max: 1` puis relancer `dvc repro`, soit faire charger le modèle du registre par l'API. Ce sera
utile pour notre projet.

### 3.6 Tests et exercices

| Ajout | Fichier | Ce qu'il garantit |
|---|---|---|
| `ValueError` si `ngram_max < 1` | `src/train.py` | `construire_pipeline(0, 2, 42)` créait `ngram_range=(1, 0)` sans erreur ; l'échec n'arrivait qu'au `fit()` |
| test paramétré (0 et -1) | `tests/test_train.py` | l'exercice 1 ne régresse pas |
| `test_seed_du_run_vient_de_params_yaml` | `tests/test_mlflow_tracking.py` | la graine journalisée est lue dans `params.yaml` ; le test écrit 43, car avec 42 il passerait même si la valeur était codée en dur |
| point d'entrée `promote` | `MLproject` + `tests/test_pipeline_files.py` | exercice bonus : `mlflow run . -e promote` |

```
pytest -q
34 passed in 140.32s (0:02:20)
```

Les tests créent chacun une base MLflow temporaire (`tmp_path`) : ils ne touchent ni `mlflow.db` ni
`models/` du projet, et leur résultat ne dépend pas d'une expérience DVC en cours.

### 3.7 MLflow Projects (bonus)

`mlflow run . -e train -P ngram_max=3 --experiment-name sentiment-app --env-manager local` a créé un run
(F1 0,7693) nommé automatiquement `rambunctious-bat-251`. `mlflow run . -e promote` a créé la **version 2** du
modèle, et l'alias `champion` l'a suivie sans changement de code client. Cette version 2 du même run a
ensuite été supprimée (06/12/2026) pour revenir à une seule version, alias `champion`.

Mais `mlflow run` ne connaît pas DVC. Il a écrasé `models/sentiment.joblib` et `metrics.json`, et `dvc status`
indiquait ensuite `changed outs`. Retour à l'état commité :

```bash
dvc checkout -f                    # le modèle, depuis le cache DVC
git checkout models/metrics.json   # la métrique (cache: false, donc suivie par Git)
```

Conclusion du bonus : `MLproject` dit **comment lancer** une étape, `dvc.yaml` dit **ce qui dépend de quoi**
et ne relance que ce qui a changé. Les deux se complètent.

---

## 4. Configurations ajoutées pour les incompatibilités

| # | Incompatibilité | Configuration retenue |
|---|---|---|
| 1 | Projet dans un sous-dossier d'un dépôt Git | `dvc init --subdir` |
| 2 | Git Bash réécrit `/tmp/dvc-remote` en chemin Windows personnel | `MSYS_NO_PATHCONV=1` devant la commande DVC ; ou PowerShell |
| 3 | `export` n'existe pas sous PowerShell | `$env:MLFLOW_TRACKING_URI="sqlite:///mlflow.db"` ; sous Git Bash, `export` fonctionne |
| 4 | `metrics.json` ignoré par le `.gitignore` fourni | `models/*` et `!models/metrics.json` |
| 5 | `mlflow run` désynchronise les sorties DVC | `dvc checkout -f` et `git checkout models/metrics.json` ; relancer ensuite par `dvc repro` |
| 6 | Accents mal affichés dans la console Windows | `export PYTHONUTF8=1` |
| 7 | Message `mlflow.agent.hint` ajouté par MLflow 3.18 à chaque commande | `export MLFLOW_DISABLE_AGENT_HINT=1` |
| 8 | Disque presque plein | `pip install --no-cache-dir` |
| 9 | Avertissements « LF will be replaced by CRLF » | sans effet sur le TP : les fichiers restent identiques pour DVC, qui travaille sur les sorties |
| 10 | La CI du dépôt (`ruff check .`, règles E, F, I, B) a refusé 8 lignes du kit fourni | corrigées plutôt qu'exclues : imports triés, `pandas` inutilisé retiré, `zip(..., strict=True)`, variable `l` renommée, `pytest.raises(MlflowException)` au lieu de `Exception` ; toujours 34 tests verts |

Variables utilisées dans notre session Git Bash, dans le dossier `tp5-mlflow-dvc/` :

```bash
source .venv/Scripts/activate
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db PYTHONUTF8=1 MLFLOW_DISABLE_AGENT_HINT=1 MSYS_NO_PATHCONV=1
```

---

## 5. Ce que nous en retenons pour notre projet (incidentsIT)

- Notre projet compare déjà des modèles à la main (TF-IDF mots seuls, mots et caractères). Un run MLflow par
  essai nous aurait évité de recopier les scores dans un document.
- Le seuil de promotion ressemble à notre critère d'acceptation (F1 macro). Un code de retour non nul dans la
  CI empêcherait de livrer un modèle sous le seuil.
- Le jeu de 47 837 tickets est trop gros pour Git : c'est exactement le cas d'usage de `dvc add` et d'un stockage
  partagé entre nous deux.

---

## 6. Commits de la branche

| Commit | Étape |
|---|---|
| `00f78a3` | projet initial (code du prof, sans le CSV) |
| `7ba1d26` | `dvc init --subdir` |
| `95b2917` | données suivies par DVC (`demo_reviews.csv.dvc`) |
| `ce24b7f` | stockage distant |
| `72e8d79` | correction du chemin du stockage (Git Bash) |
| `1ba79b7` | pipeline exécuté, `dvc.lock` |
| `c65878a` | `metrics.json` suivi par Git |
| `a058acc` | exercices 1, 2 et bonus, 34 tests |
| (dernier) | rapport, compte rendu, déroulé complété, captures |
