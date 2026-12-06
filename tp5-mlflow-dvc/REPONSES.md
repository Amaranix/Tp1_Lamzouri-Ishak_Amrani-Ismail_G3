# TP 5 : MLflow, MLOps et DVC, réponses

**Binôme :** Lamzouri Ishak ([@inazuma2004](https://github.com/inazuma2004)) et Amrani Ismail
([@Amaranix](https://github.com/Amaranix)), groupe 3 · **Enseignant :** A. Larhlimi ·
**Exécution :** 23/11/2026, complétée le 06/12/2026 · **Étiquette :** `tp5`

Ce fichier s'appelait `RAPPORT.md` dans l'énoncé du TP5 ; il porte le nom demandé par la liste des
livrables (`livrable.md`) : `REPONSES.md`.

**Poste :** Windows 11, Python 3.13.9, MLflow 3.18.0, DVC 3.67.1, scikit-learn 1.9.1
**Compte rendu détaillé :** [`COMPTE_RENDU.md`](COMPTE_RENDU.md) · **déroulé rempli :** [`TP5_complet.md`](TP5_complet.md)

## 1. Les trois essais

Données : 290 avis générés, 217 en entraînement et 73 en test après dédoublonnage (`prepare`).
Mêmes données, même graine (42), `min_df = 2` ; seul `ngram_max` change.

| n-gramme | Vocabulaire | F1 macro (test) | Erreurs sur 73 | Run MLflow |
|---|---:|---:|---:|---|
| 1 (mots seuls) | 65 termes | **0,8445** | 10 | `832c5c3ace0149448f860da18d07fea9` |
| 2 (référence) | 222 termes | 0,8368 | 11 | `c06d53804d5540dba5a3809240dcc7fc` |
| 3 | 472 termes | 0,7693 | 15 | `2ab11787feee437ebfe31ee744ceb8b9` |

Repère : un modèle qui répond toujours « neutre » (classe majoritaire) obtient 0,2321 de F1 macro.
Les trois F1 sont identiques au quatrième chiffre à ceux de l'énoncé, malgré des versions plus
récentes de MLflow et de scikit-learn.

## 2. Réponses aux questions

**Q1. Pourquoi le F1 macro et non l'exactitude ?** Les classes sont déséquilibrées : 116 avis
neutres sur 217 en entraînement, 39 sur 73 en test. Répondre « neutre » à tout donne déjà 53 %
d'exactitude, mais un F1 macro de 0,23, car le F1 macro donne le même poids aux trois classes.
Notre modèle de référence le montre : exactitude 0,849, mais rappel des négatifs de 0,647 seulement
(11 négatifs sur 17 retrouvés). Si l'on compare deux modèles dont l'un retrouve mieux les neutres et
l'autre mieux les négatifs, l'exactitude peut préférer le premier, alors que pour un service client
rater un avis négatif coûte plus cher.

**Q2. Meilleur modèle et vocabulaire.** Les mots seuls (n = 1) gagnent, avec 0,8445. Un vocabulaire plus
riche n'améliore donc pas toujours le résultat : passer de 1 à 3 multiplie les termes par 7 (65 à 472)
pour 217 avis seulement. La plupart des trigrammes n'apparaissent que dans 2 ou 3 avis : le modèle
apprend des formulations précises au lieu de mots qui reviennent (sur-apprentissage), et ces poids
sont dilués sur des colonnes presque vides. L'écart entre n = 1 et n = 2 n'est que d'**une erreur**
(10 contre 11 sur 73 avis) : sur un jeu aussi petit, il n'est pas significatif. Seule la chute de n = 3
(15 erreurs) est nette.

**Q3. Où sont les informations dans MLflow.** Dans la page d'un run : l'onglet *Overview* donne les
paramètres (`ngram_range`, `min_df`, `seed`) et la métrique `f1_macro` ; l'onglet *Artifacts* contient
`metrics.json`. Chemin du modèle de notre meilleur run (n = 1) : `models:/m-ee2ba96cd19240c790797401e559d99b`,
stocké dans `mlruns/1/models/m-ee2ba96cd19240c790797401e559d99b/artifacts`. Avec MLflow 3, le modèle est
un *logged model* à part, et non un dossier `model/` dans les artefacts du run. Captures :
`docs/captures/`.

**Q4. Rôle de l'alias `champion`.** C'est une étiquette mobile, posée sur la version du registre qui est en
service. `predict.py` charge `models:/sentiment@champion` : pour déployer un nouveau modèle, ou pour revenir
en arrière, on déplace l'alias, sans modifier ni redéployer le code client. Avec `models:/sentiment/1`, chaque
changement de modèle demanderait de modifier le code. Nous l'avons vu : `mlflow run . -e promote` a créé la
version 2, l'alias l'a suivie, et `predict.py --registre` n'a pas changé.

**Q5. Code de retour non nul.** `promote.py` renvoie 1 en cas de refus (F1 0,8445 < 0,85 dans notre essai).
Pour un shell ou une CI, un code non nul signifie un échec : l'étape échoue, les étapes suivantes
(déploiement) ne s'exécutent pas, et le pipeline s'affiche en rouge. Un modèle trop faible ne peut donc pas
partir en production par erreur. Avec un simple `print` et un code 0, la CI continuerait.

**Q6. Contenu de `data/demo_reviews.csv.dvc`.** Il contient l'empreinte du fichier (`md5: f6220b98a08c8f809f6780dc0ee85aa3`),
sa taille (18 230 octets) et son chemin. Git suit ce pointeur de quelques lignes ; le CSV lui-même
est dans le cache DVC et dans le stockage distant, et `data/.gitignore` empêche Git de le prendre. Changer
les données change l'empreinte : le commit Git date donc la version des données.

**Q7. `dvc pull` après suppression.** Nous avons supprimé `data/` et le cache `.dvc/cache`. Piège
rencontré : `data/` contenait aussi le pointeur `.dvc`, et `dvc pull` ne savait plus quoi récupérer.
Après `git checkout -- data`, qui restaure le pointeur, `dvc pull` a affiché `1 file fetched and 1 file added`.
Le fichier restauré a la même empreinte MD5 que la sauvegarde. Le stockage distant est la source commune
de l'équipe : Ismail clone le dépôt (code et pointeurs), puis `dvc pull` lui donne exactement les mêmes
données, sans les faire passer par Git.

**Q8. `deps`, `params`, `outs`, `metrics`.** `deps` : les fichiers dont l'étape dépend (code et données). Si
leur empreinte change, l'étape est relancée. `params` : les clés de `params.yaml` lues par l'étape. Seules
ces clés comptent, pas tout le fichier. `outs` : les fichiers produits, mis en cache par DVC. `metrics` :
une sortie lisible par `dvc metrics show` et `dvc exp show`. Modifier `src/train.py` relance `train`
seulement, car il n'est pas une dépendance de `prepare`. C'est arrivé après l'exercice 1 :
`changed deps: modified: src\train.py`, puis `Stage 'prepare' didn't change, skipping`.

**Q9. `min_df` de 2 à 3.** Seule `train` est réexécutée (F1 **0,8312**, comme attendu), parce que `min_df`
n'est déclaré que dans les `params` de `train`. Un second `dvc repro` répond `Data and pipelines are up to date.`

**Q10. `dvc exp show`.** La ligne de la branche (chez nous `tp5-mlflow-dvc`, `master` dans l'énoncé)
montre l'état commité : `ngram_max = 2`, F1 0,8368. La ligne `workspace` montre les fichiers actuels.
`dvc exp run` applique l'expérience à l'espace de travail : `params.yaml` contient `ngram_max: 3` et
`models/metrics.json` contient 0,7693, d'où ce score sur `workspace`. `git checkout params.yaml`
puis `dvc repro` reviennent à la référence. Point à corriger que nous avons trouvé : le `.gitignore` fourni
ignore tout `models/`, donc `metrics.json` n'était pas dans Git, et la ligne commitée affichait `!` au lieu de
0,8368. Nous l'avons rendu suivi (`!models/metrics.json`).

**Bonus. `dvc.yaml` et `MLproject`.** `MLproject` décrit **comment lancer** une étape (un point d'entrée,
ses paramètres, son environnement) et enregistre un run. `dvc.yaml` décrit **ce qui dépend de quoi** :
données, code, paramètres et sorties, avec leur empreinte. `MLproject` ne sait pas que `train` a besoin de
`prepare`, ne met pas les sorties en cache et relance tout à chaque fois. Nous l'avons constaté :
`mlflow run -P ngram_max=3` a écrasé `models/sentiment.joblib` et `metrics.json` sans mettre à jour
`dvc.lock`, et `dvc status` signalait ensuite `changed outs`. Il a fallu `dvc checkout -f` et
`git checkout models/metrics.json` pour revenir à la référence. `MLproject` ne remplace donc pas
`dvc.yaml`.

## 3. Questions de réflexion du rappel (`TP5_rappel_MLflow_MLOps_DVC.md`)

| Question du rappel | Réponse |
|---|---|
| 1. Pourquoi `ngram_max = 3` ne gagne pas, pourquoi `n = 1` est le meilleur | question 2 ci-dessus |
| 2. `deps`, `params`, `outs`, `metrics` ; modifier `src/train.py` | question 8 ci-dessus |
| 3. Étapes rejouées après `min_df` | question 9 ci-dessus |
| 4. Les lignes de `dvc exp show` | question 10 ci-dessus |
| 6. Charger `models:/sentiment@champion` | question 4 ci-dessus |
| 7. Rôle de `promote.min_f1`, échec de la CI | questions 5 ci-dessus et section 5 ci-dessous |

**Q5 du rappel. Pourquoi committer `dvc.lock` avec `dvc.yaml` ?** `dvc.yaml` décrit le pipeline :
quelles étapes, avec quelles dépendances et quels paramètres. `dvc.lock` enregistre ce qu'a donné la
dernière exécution : l'empreinte MD5 de chaque dépendance, la valeur de chaque paramètre et l'empreinte
de chaque sortie. Notre `dvc.lock` fige par exemple `train.ngram_max: 2`, `min_df: 2` et les empreintes
de `data/prepared` et de `models/sentiment.joblib`. Commités ensemble, ils permettent à un collègue
de faire `dvc pull`, qui récupère exactement ces sorties dans le stockage distant, puis `dvc repro`,
qui répond `Data and pipelines are up to date.`, et d'obtenir le même F1 (0,8368) sans réentraîner.
S'il ne récupère que `dvc.yaml`, DVC ne connaît aucune exécution de référence : `dvc pull` ne sait pas
quelles versions des sorties télécharger, et `dvc repro` relance tout le pipeline. Le résultat
dépend alors de son poste et de ses versions de bibliothèques, et rien ne prouve qu'il retrouve nos
chiffres. C'est l'équivalent de `requirements.lock` pour les données et les modèles.

## 4. Captures de `mlflow ui`

**(a) Comparaison des trois essais** : seul `ngram_range` varie (1-1, 1-2, 1-3) ; `min_df = 2` et
`seed = 42` sont identiques ; `f1_macro` vaut 0,845, 0,837 et 0,769.

![Comparaison des trois essais dans mlflow ui](docs/captures/01-comparaison-essais.png)

**(b) Registre** : le modèle `sentiment`, version 1, alias `champion`, issu du run `tfidf-logreg-ngram1`
(capture du 06/12/2026). L'exercice bonus (`mlflow run . -e promote`) avait enregistré une version 2 du
**même** run, et l'alias `champion` l'avait suivie. Une deuxième version d'un modèle identique n'apporte
rien, et le livrable attend une seule version : le 06/12, nous avons reposé l'alias sur la version 1
(`set_registered_model_alias`) puis supprimé la version 2 (`delete_model_version`).
`predict.py --registre` répond toujours `positif` sur « Le film est excellent, je recommande. ».

![Registre MLflow : sentiment, alias champion](docs/captures/03-registre.png)

Le détail d'un run (paramètres, métrique, modèle enregistré) est dans
[`docs/captures/02-run-ngram1.png`](docs/captures/02-run-ngram1.png).

## 5. Sortie de `pytest -q`

```
..................................                                       [100%]
34 passed in 140.32s (0:02:20)
```

Les 30 tests fournis passent, ainsi que 4 tests ajoutés : `ngram_max` 0 et -1 refusés (exercice 1),
graine du run lue dans `params.yaml` (exercice 2), point d'entrée `promote` (exercice bonus).

## 6. Seuil `min_f1`

Nous gardons **0,80**. Le modèle naïf fait 0,23 et nos trois essais vont de 0,77 à 0,84. 0,80 écarte
le modèle à trigrammes (0,7693) et accepte les deux autres, avec une marge de 3 à 4 erreurs sur
73 avis. Un seuil de 0,85 refuserait tout modèle de ce jeu, comme notre essai l'a montré
(code de retour 1). Sur le jeu Allociné (20 000 avis) du TP 1, il faudrait remonter ce seuil.
