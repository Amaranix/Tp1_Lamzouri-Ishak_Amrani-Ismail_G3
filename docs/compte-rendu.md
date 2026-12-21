# Compte rendu final : sentiment-app, de la fiche de cadrage au RAG local

| | |
| --- | --- |
| **Module** | Développement et déploiement d'applications intelligentes |
| **Enseignant** | A. Larhlimi |
| **Binôme (groupe 3, IAD)** | **Lamzouri Ishak** ([@inazuma2004](https://github.com/inazuma2004)) · **Amrani Ismail** ([@Amaranix](https://github.com/Amaranix)) |
| **Dépôt** | [Amaranix/Tp1_Lamzouri-Ishak_Amrani-Ismail_G3](https://github.com/Amaranix/Tp1_Lamzouri-Ishak_Amrani-Ismail_G3) |
| **Version remise** | étiquette `compte-rendu-final`, 21/12/2026 |
| **Périmètre** | tous les TP du module, du cadrage (TP1) au déploiement Docker Compose (30/11/2026) et à l'assistant RAG local (TP7, 07/12/2026) |

La première version de ce document (TP1 à TP3, étiquette `compte-rendu`, 12/10/2026) reste
consultable dans l'historique. Celle-ci la remplace : elle couvre tout le projet et corrige deux
chiffres qui ne correspondaient plus au modèle versionné (voir la section 7, point 7).

**Les séances, dans l'ordre.** TP1 cadrage · TP2 modèle · TP3 API · TP4 tests et seuil
d'abstention · TP5 interface Streamlit · TP6 paquet installable · TP MLflow et DVC (dossier
[`tp5-mlflow-dvc/`](../tp5-mlflow-dvc/)) · TP Docker Compose (dossier [`tp6-docker/`](../tp6-docker/)) ·
TP7 assistant RAG local (dossiers `rag/` et `llm/`). Le TP MLflow et le TP Docker portent les numéros 5 et 6 du manuel de cours, d'où les noms de dossiers.

---

## 1. Le besoin et son cadrage

Une équipe de relation client traite ses avis dans l'ordre d'arrivée. Un client furieux attend
donc autant qu'un client ravi. Le besoin (cas 3) : **faire remonter les avis négatifs en tête de
file**. Nous avons comparé trois approches pendant le TP1 (fiches dans [`docs/cadrage/`](cadrage/)) :
des règles métier (cas 1), une recherche documentaire (cas 2) et l'apprentissage supervisé (cas 3).
Les critères du cours ont tranché pour un classifieur supervisé, et chacun a joué un rôle précis :

- **(a) des données étiquetées existent.** Les avis notés en étoiles portent leur étiquette : une
  ou deux étoiles pour négatif, quatre ou cinq pour positif. Sans ce critère, il aurait fallu payer
  une annotation, et des règles auraient été plus raisonnables.
- **(b) le résultat se vérifie.** Un classifieur se mesure sur un jeu de test tenu à l'écart (F1,
  rappel, matrice de confusion), et ses coefficients disent quels mots ont pesé. C'est ce qui nous a
  permis, au TP4, de montrer où le modèle se trompe (section 4) plutôt que de l'affirmer.
- **(c) le coût par requête est faible.** Des milliers d'avis par jour rendent un grand modèle de
  langage hors budget. TF-IDF et une régression logistique répondent en quelques millisecondes sur
  un processeur ordinaire, sans GPU ni service payant.
- **(d) une erreur coûte peu.** Un avis négatif mal classé ne disparaît pas : il reste dans la file
  normale. Ce critère justifie aussi le seuil d'abstention (section 5) : quand le modèle hésite, un
  humain décide.

Critère d'acceptation fixé au cadrage : **F1 macro ≥ 0,85** sur le jeu de test, avec une attention
particulière au rappel des avis négatifs, ceux que le métier veut voir en premier.

## 2. L'architecture du dépôt

Le dépôt a grandi à chaque séance sans rien jeter : le code du TP2 est encore appelé par l'API du
TP3, testé au TP4, affiché au TP5 et empaqueté au TP6.

```text
sentiment-app/
├── src/               # TP2 : make_demo, train, evaluate ; TP4 : courbe_seuil, bilan_jeu_or
├── api/               # TP3 : FastAPI, /health et /predict ; contrat /v1 protégé par clé ; TP7 : /v1/rag
├── rag/, llm/         # TP7 : découpage, index ChromaDB, recherche, génération JSON validée, client Ollama
├── tests/             # TP1 à TP7 : 147 tests (environnement, modèle, API, limites, paquet, RAG)
├── ui/                # TP5 : interface Streamlit, client HTTP séparé de l'affichage
├── sentiment_app/     # TP6 : paquet installable, commande « sentiment »
├── data/              # jeux d'essai versionnés : jeu d'or, avis d'exemple, échantillon ; corpus et questions du TP7
├── models/            # metrics.json versionné ; sentiment.joblib ignoré par Git
├── docs/              # fiches de cadrage, bilans par semaine, journal, ce compte rendu
├── tp5-mlflow-dvc/    # TP MLflow et DVC : suivi des essais, registre, pipeline reproductible
├── tp6-docker/        # TP Docker : image en deux étapes, pile api + ui (+ mlflow), image autonome
├── installateur/      # scripts de l'installateur Windows ; setup.exe joint à la release v1.0.0
└── .github/workflows/ # CI : Ruff, mypy, pytest et couverture ; réception Docker Compose
```

**Ce qui est versionné, ce qui ne l'est pas, et pourquoi.** Git garde ce qu'un humain écrit et
relit : le code, les tests, la configuration (`requirements.txt`, `pyproject.toml`, `params.yaml`,
`dvc.yaml`), la documentation et **`models/metrics.json`**. Il ne garde pas ce qui se régénère ni
ce qui est secret : `.venv/`, les caches, `.env`, `data/demo_reviews.csv` (recréé par
`python src/make_demo.py`) et **`models/sentiment.joblib`**.

- `metrics.json` pèse quelques centaines d'octets, se lit dans un diff et sert de **contrat** :
  la CI vérifie que le F1 versionné dépasse 0,85 sans jamais charger le modèle, et l'historique Git
  montre l'évolution de la qualité commit après commit.
- `sentiment.joblib` est un binaire dérivé : Git ne sait pas en montrer les différences, et chaque
  réentraînement ajouterait une copie complète à l'historique. Il se régénère en une commande
  (`python src/train.py`). Enfin, joblib s'appuie sur pickle : charger un fichier de modèle exécute
  du code, et ne doit donc concerner que des fichiers produits par notre propre pipeline.

Au TP MLflow et DVC, nous avons appliqué la même logique aux données : Git suit le pointeur
`data/demo_reviews.csv.dvc` (empreinte MD5 et taille), et le fichier lui-même va dans le cache et
dans le stockage distant de DVC. Au TP Docker, la même frontière a été tracée une troisième fois,
dans `.dockerignore` : ni `.env` ni le modèle ne doivent entrer dans l'image.

## 3. Le modèle

**Données.** Le jeu de démonstration (`src/make_demo.py`, graine fixe) compte 290 avis, 145
positifs et 145 négatifs : 80 nettement positifs, 80 nettement négatifs, et 130 avis volontairement
difficiles (100 mitigés, dont le sentiment est celui de la conclusion, et 30 neutres rattachés à la
classe la plus proche). Au TP2, nous avons aussi
entraîné le même pipeline sur 20 000 avis Allociné pour vérifier qu'il tenait à l'échelle.

**Découpage avant vectorisation.** `train_test_split` sépare 80 % d'entraînement et 20 % de test,
stratifié, avec la graine 42, **avant** toute transformation. Le vocabulaire et les poids IDF sont
ensuite appris sur la seule partie d'entraînement. Si l'on vectorisait les 290 avis avant de
découper, les mots propres au test entreraient dans le vocabulaire : le test aurait fui dans
l'entraînement et le score serait optimiste.

**Pipeline.** `TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)` puis
`LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)`, sauvegardés
ensemble dans un seul `Pipeline` : l'API applique ainsi exactement la transformation apprise.

**Résultats.**

| Jeu | Entraînement / test | Vocabulaire | F1 macro | Exactitude | Rappel négatif | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Démonstration (modèle versionné) | 232 / 58 | 316 termes | **0,879** | 0,879 | **0,931** | `models/metrics.json` du 09/11/2026 |
| Allociné | 16 000 / 4 000 | 149 529 termes | 0,9205 | 0,9205 | 0,911 | notre exécution du TP2, 12/10/2026 |

Le modèle servi par l'API, l'interface et le jeu d'or est celui du jeu de démonstration : c'est lui
que décrit `metrics.json`. Les deux dépassent le seuil de 0,85.

![Matrice de confusion du modèle versionné](images/matrice_confusion.png)

**Lecture de la matrice** (58 avis de test, `python src/evaluate.py`) : 27 négatifs sur 29 sont
retrouvés, d'où un rappel négatif de 0,931, la qualité qui compte pour le métier. Les erreurs sont
dissymétriques : seulement 2 négatifs passent pour positifs, mais 5 positifs sont pris pour des
négatifs. `class_weight="balanced"` et des avis mitigés dont la moitié négative pèse lourd poussent le
modèle à voir du négatif au moindre doute. Pour une file prioritaire, c'est la bonne erreur : un avis
positif remonté par erreur coûte une lecture, un avis négatif manqué coûte un client.

**Suivi des expériences (TP MLflow et DVC).** Sur la version à trois classes du kit
(`tp5-mlflow-dvc/`), chaque entraînement est devenu un run MLflow :

| n-grammes | Vocabulaire | F1 macro | Erreurs sur 73 | Run MLflow |
| --- | --- | --- | --- | --- |
| 1 | 65 termes | **0,8445** | 10 | `832c5c3a…` |
| 2 (référence) | 222 termes | 0,8368 | 11 | `c06d5380…` |
| 3 | 472 termes | 0,7693 | 15 | `2ab11787…` |

Ajouter des n-grammes n'aide pas sur 217 avis d'entraînement : à n = 3, il y a deux fois plus de
termes que d'avis, et le modèle apprend des tournures exactes. L'écart entre n = 1 et n = 2 tient à
**un seul** avis : il n'est pas significatif. Le meilleur run (n = 1) a été promu dans le registre MLflow :
une seule version du modèle `sentiment`, sous l'alias `champion`. Les réponses aux questions et les
deux captures de `mlflow ui` (comparaison des essais, registre) sont dans
[`tp5-mlflow-dvc/REPONSES.md`](../tp5-mlflow-dvc/REPONSES.md). Avec un seuil de promotion relevé à 0,85, le script refuse la promotion et
renvoie le code 1 : une CI s'arrêterait avant le déploiement.

## 4. L'analyse des erreurs

**Les 7 erreurs du jeu de test sont toutes des avis mitigés construits en deux temps** : une première
moitié d'un signe, un connecteur (« sauf que ensuite », « avant que », « puis », « mais finalement »),
puis une conclusion de l'autre signe. Trois exemples tirés de nos données :

| Vérité → prédiction (score) | Avis |
| --- | --- |
| positif → négatif (0,64) | « Commande jamais reçue et remboursement en attente au début, sauf que ensuite je recommande sans hésiter. » |
| négatif → positif (0,69) | « Service impeccable et livraison en avance les premiers jours, avant que notice incompréhensible et pièces manquantes. » |
| positif → négatif (0,57) | « Se casse au bout de deux utilisations à la livraison, mais finalement excellent rapport qualité prix. » |

**Le mécanisme.** TF-IDF est un sac de mots : il compte les termes et oublie leur ordre. Le modèle
additionne donc le poids de « jamais reçue » et « remboursement » avec celui de « recommande », sans
savoir que la conclusion, placée après le connecteur, porte le vrai verdict. Les bigrammes ne
suffisent pas : « sauf que » est un bigramme, mais rien ne lui donne le pouvoir d'inverser ce qui
précède. Quand la première moitié contient les mots les plus marqués du corpus (« cassé », « jamais
reçue », « impeccable »), elle gagne.

**Ce que le seuil corrige déjà.** Cinq des sept erreurs ont un score entre 0,53 et 0,57 : le modèle
hésitait, et l'abstention (section 5) les envoie à un humain. Les deux erreurs restantes (0,64 et
0,69) sont des erreurs **sûres d'elles** : aucun seuil raisonnable ne les rattrape.

**Le jeu d'or le confirme.** Sur les 20 avis écrits à la main (`python src/bilan_jeu_or.py`) : 11
justes, 8 abstentions et 1 erreur franche, déclarée en `xfail(strict=True)` : « réactif, aimable et
merci » sont absents du vocabulaire, et seul « service client » est reconnu, un terme vu surtout
dans des avis négatifs. Les abstentions frappent l'ironie (« Super, la boîte était vide », 0,57) et
les avis mitigés (« Bon produit, mais le service après-vente est décevant », 0,55).

**Ce qu'il faudrait pour les corriger.** Un modèle qui lit l'ordre des mots : un encodeur contextuel
pour le français (CamemBERT, ou un modèle de phrases multilingue), entraîné sur des avis mitigés
étiquetés par leur conclusion. Plus modestement, une classe « mitigé » explicite plutôt qu'un
binaire forcé. Les deux coûtent plus cher (critère c) et demandent de nouvelles étiquettes (critère
a) : à notre échelle, le seuil d'abstention est le meilleur rapport qualité-prix.

## 5. L'interface, le seuil d'incertitude et la mise en service

**Le seuil.** Sous une confiance de **0,60**, l'API ne tranche pas : elle répond `INDETERMINE`, et
l'interface affiche « Je ne sais pas : à faire vérifier par un humain ». Mesure sur les 58 avis de test
(`python src/courbe_seuil.py`) :

| Seuil | Avis traités seuls | Exactitude sur ces avis | Erreurs | Vers un humain |
| --- | --- | --- | --- | --- |
| 0,50 | 58 (100 %) | 87,9 % | 7 | 0 |
| 0,55 | 47 (81 %) | 91,5 % | 4 | 11 |
| **0,60** | **42 (72 %)** | **95,2 %** | **2** | **16 (28 %)** |
| 0,70 | 37 (64 %) | 100 % | 0 | 21 |
| 0,80 | 13 (22 %) | 100 % | 0 | 45 |

![Effet du seuil d'abstention](images/courbe_seuil.png)

**L'arbitrage.** À 0,60, on évite **5 des 7 erreurs** au prix de 16 avis sur 58 relus par un agent,
soit un peu plus d'un sur quatre. Monter à 0,70 supprime les deux dernières erreurs, mais envoie 21
avis en relecture et n'automatise plus que 64 % du flux. Ces deux erreurs sont des erreurs sûres
d'elles (section 4) : pour les rattraper, il faudrait faire relire presque tout. Nous avons donc gardé
0,60, le point où chaque avis relu en plus évite encore une erreur. Une limite : ce seuil a été choisi
en regardant les 58 avis qui servent aussi à le mesurer. Une validation séparée donnerait un chiffre
moins optimiste.

![L'interface sur un texte inconnu](images/interface_abstention.png)

**L'interface (TP5)** est un client de l'API : `ui/client.py` envoie les requêtes et traduit chaque
code d'erreur en message, et `ui/app.py` ne fait qu'afficher. Elle n'importe jamais le modèle : un
réentraînement ne la touche pas. Elle traite aussi un fichier CSV entier et compte les avis à relire.

**De la machine du développeur à n'importe quelle machine.**

- **API (TP3).** FastAPI, entrées validées par Pydantic (texte vide ou trop long : 422). Le modèle
  est chargé au démarrage : sans lui, l'API refuse de démarrer plutôt que de répondre 503.
- **Contrat `/v1`.** Clé d'API, rôles `client` et `admin`, et un format d'erreur stable. La CI
  mesurait **97,83 %** de couverture de `api/` au TP4.
- **Paquet (TP6).** Une roue `sentiment_app-1.0.0-py3-none-any.whl` (étiquette `v1.0.0`) qui
  embarque le modèle, et une commande `sentiment`. `tests/test_paquet.py` vérifie le paquet
  installé, le modèle embarqué dans la roue et le code de retour de la commande ;
  `scripts/verifier_livrable.py` contrôle le livrable. Pour un client sans Python, un installateur
  Windows (`installateur/`, Python embarqué) produit `sentiment-app-1.0.0-setup.exe` (58 Mo), publié
  avec la roue dans la [release `v1.0.0`](https://github.com/Amaranix/Tp1_Lamzouri-Ishak_Amrani-Ismail_G3/releases/tag/v1.0.0),
  avec les empreintes SHA-256.
- **Docker.** Une image de l'API en deux étapes, sous un utilisateur non root, avec un `HEALTHCHECK` :

  | Version de l'image | Taille | Reconstruction après une modification du code |
  | --- | --- | --- |
  | v1 | 707 Mo | 57,8 s |
  | v2 | 557 Mo | 2,1 s, grâce à l'ordre des couches |

  La pile Compose (`api` et `ui`, MLflow en profil facultatif) passe le test de réception
  **9/9** sur GitHub Actions, puis sous Windows avec Docker Desktop (07/12, revérifié le 21/12), et
  les tests de conformité donnent **25 passed**. `MODEL_PATH` se règle désormais par l'environnement
  ou par `.env`, et le test de réception vérifie aussi qu'aucun `.venv` n'est copié dans l'image. En bonus,
  `Dockerfile.autonome` embarque le modèle : l'image démarre `healthy` sans aucun volume et répond
  `negatif` (0,6531) à l'avis négatif du test.

## 6. L'assistant RAG local (TP7)

Le TP7 ajoute à l'application un assistant qui répond aux questions sur le cours à partir de ses
propres documents, sans rien envoyer hors de la machine. Le corpus (`data/corpus/`, énoncés des TP
et supports du cours) est découpé en **246 passages** de 150 mots, vectorisés par le modèle
multilingue Granite (dimension 384) et rangés dans ChromaDB. Une question suit le chemin suivant :

1. **Recherche** des 4 passages les plus proches ; sous un score de **0,59**, le modèle de langue
   n'est pas appelé et l'assistant s'abstient.
2. **Génération** par `qwen2.5:3b` via Ollama, sur la boucle locale, au format JSON imposé.
3. **Validation** par Pydantic : une sortie invalide est relancée une fois, puis l'assistant
   s'abstient. Chaque citation doit figurer mot pour mot dans un passage retrouvé, sinon elle est
   rejetée ; une demande de note individuelle est refusée avant toute génération.

Les routes `POST /v1/rag/ask`, `GET /v1/rag/stats` et `POST /v1/rag/ingest` s'ajoutent à l'API
(activées par `RAG_ENABLED=1`). Mesures du 21/12/2026 sur le code final (`python -m rag.eval`) ;
le détail des essais est dans le [rapport du TP7](RAPPORT_TP7.md) :

| Mesure (15 questions : 10 du cours, 5 hors corpus) | Résultat |
| --- | --- |
| Rappel@4 de la recherche sur les questions du cours | **1,00** |
| Abstention sur les questions hors corpus (Qwen 2.5 3B) | **1,00** (5 sur 5) |
| Citations exactes (Qwen 2.5 3B) | 0,30 (3 sur 10) |
| Appels au modèle de langue | 14 sur 15 : la demande de note est refusée sans appel |
| Document piégé (consigne cachée en commentaire HTML) | 0 réponse détournée sur 6 essais |
| Tests RAG et intégration API | 22 réussis, avec un LLM simulé et le vrai index |

Le point faible est la génération : avec `llama3.2:1b`, aucune citation n'était valide. Le passage à
Qwen et le contrôle des citations rendent l'assistant prudent plutôt que juste : il préfère
s'abstenir que répondre sans source vérifiable.

## 7. Ce qui a échoué

1. **Python 3.13 et des roues absentes (TP1).** `pyarrow` et `shap`, figés dans l'ancien fichier
   de verrouillage, n'avaient pas de roue pour Python 3.13 sous Windows : l'installation partait en
   compilation et échouait. Nous avons gardé les dépendances utiles et refait l'environnement.
2. **18 erreurs au lieu de 7 (TP2).** `src/evaluate.py` évaluait le modèle Allociné, présent sur le
   disque, sur les avis de démonstration : son vocabulaire de cinéma n'y était pas adapté. Les 7
   erreurs de l'énoncé concernent le modèle entraîné sur la démonstration ; nous avons réentraîné.
3. **Collecte des tests interrompue (TP4).** `import hypothesis` sans protection bloquait
   `pytest --collect-only`. Nous avons remplacé l'import par `pytest.importorskip("hypothesis")`.
4. **La commande `sentiment` hors du dépôt (TP6).** `FileNotFoundError` sur le modèle, et un
   `sys.path` bricolé dans `api/model.py`. Corrigé par la variable `SENTIMENT_MODELE` et par un
   import direct du paquet.
5. **MLflow et DVC sous Windows.** Git Bash a réécrit `/tmp/dvc-remote` en un chemin propre à notre
   poste, inscrit dans `.dvc/config` : corrigé avec `MSYS_NO_PATHCONV=1`. Le `.gitignore` du kit
   ignorait aussi `metrics.json`, et `dvc exp show` affichait `!` au lieu de la référence : corrigé
   par `models/*` et `!models/metrics.json`. Enfin, `mlflow run` réécrivait les sorties sans passer
   par DVC, ce que `dvc status` a signalé. Le 06/12, en vérifiant la remise, nous avons trouvé que
   `dvc.lock` était périmé : la correction Ruff de `src/prepare.py` avait changé son empreinte après le
   dernier `dvc repro`. Sur un clone neuf, `dvc repro` aurait relancé `prepare`. Nous avons committé le
   `dvc.lock` à jour, et `dvc repro` répond de nouveau « up to date ».
6. **Docker.** Le modèle à trois classes du TP5 répondait « neutre » à l'avis positif du test de
   réception. Nous servons donc un modèle positif/négatif, issu du même pipeline (F1 0,911). Puis
   le disque s'est rempli pendant les constructions et Docker Desktop a cessé de répondre : la
   réception complète (9/9) a été faite sur un moteur Linux dans GitHub Actions. Pour l'image
   autonome, la première tentative (`COPY models/model.joblib`) a échoué sur `"/models/model.joblib":
   not found` : notre `.dockerignore` exclut `models/`. Le modèle passe désormais par un second
   contexte de construction (`--build-context modele=./models`), sans retirer `models/` du
   `.dockerignore`. Sous Windows (07/12), l'image Streamlit locale a refusé de démarrer
   (`unable to find user appuser`) : la reconstruction depuis les Dockerfiles du dépôt l'a corrigé.
8. **RAG (TP7).** Le premier modèle (`llama3.2:1b`) n'a produit aucune citation valide, et le mode
   JSON simple renvoyait le schéma au lieu de la réponse : le schéma passe désormais par le paramètre
   de format d'Ollama. Qwen a d'abord donné une confiance de 100 et cité des titres : la consigne et la
   validation l'interdisent maintenant. Enfin, avec `RAG_ENABLED=1` dans le `.env` local, les tests de
   l'API chargeaient le modèle d'embedding : `tests/conftest.py` désactive le RAG avant toute fixture.
7. **Notre propre compte rendu.** La version d'octobre citait le F1 d'Allociné (0,9205) comme celui
   de `metrics.json`, et un tableau de seuil calculé avec l'ancien modèle (22 avis à relire à 0,60).
   En relançant les scripts pour cette version, nous avons constaté l'écart et corrigé les deux.

## 8. Ce que nous ferions autrement

- **Fixer le jeu de validation dès le TP2.** Le seuil, comme le choix des n-grammes, a été réglé sur
  le jeu qui sert aussi à mesurer. Nous séparerions entraînement, validation et test dès le départ.
- **Un seul modèle de référence, décrit par un seul fichier.** L'écart entre Allociné, la
  démonstration, la version à trois classes et le modèle Docker nous a coûté du temps et une erreur
  de chiffres. Un registre MLflow dès le TP2 l'aurait évité.
- **Avec une vraie équipe :** des avis réels étiquetés par leur conclusion, un encodeur contextuel
  comparé au TF-IDF sur la même validation, une surveillance de la dérive du vocabulaire, et un
  hébergement de l'image par la CI.

## 9. Répartition du travail

| Membre | Contributions principales |
| --- | --- |
| **Lamzouri Ishak** (@inazuma2004) | Dépôt et CI, fiches des cas 1 et 2, entraînement et évaluation (TP2), API (TP3), tests aux limites et seuil (TP4), client Streamlit (TP5), paquet `sentiment_app` (TP6). Exécution du TP MLflow et DVC et du TP Docker sur son poste ; rédaction de ce compte rendu. |
| **Amrani Ismail** (@Amaranix) | Fiche du cas 3, essais de l'API (T15 à T20), tests d'intégration et couverture (TP4), évaluation du lot d'avis (TP5), compatibilité et tests du paquet (TP6). Recette de chaque TP sur son propre poste ; relecture et fusion des pull requests. Commits Compose et rapport du TP Docker ; revalidation Docker sous Windows ; TP7 (assistant RAG local) et son rapport. |

Les deux membres ont commité à chaque TP ; le détail, contrôle par contrôle, est dans
[`docs/journal-tp1-tp6.md`](journal-tp1-tp6.md) ; le TP7 dans [`docs/RAPPORT_TP7.md`](RAPPORT_TP7.md).

## Reproduire les chiffres

```bash
python src/make_demo.py && python src/train.py   # models/sentiment.joblib et metrics.json
python src/evaluate.py                           # F1 0,879, matrice, 7 erreurs
python src/courbe_seuil.py                       # tableau de la section 5
python src/bilan_jeu_or.py                       # 11 justes, 8 abstentions, 1 erreur
python -m pytest -q                              # 147 passed, 1 skipped, 1 xfailed
python -m rag.ingest && python -m rag.eval        # TP7 : index de 246 passages, puis les 15 questions
python scripts/figures_compte_rendu.py           # les deux figures de docs/images/
```

## Outils d'aide à la rédaction

Nous avons utilisé des assistants d'IA (Antigravity pour la version d'octobre, Claude Code pour
celle-ci) pour structurer le texte et écrire le script des figures. Chaque chiffre a été relevé par
nos soins en relançant les scripts ci-dessus sur le modèle versionné, le 06/12/2026, puis le
21/12/2026 pour les tests, Docker et le TP7.
