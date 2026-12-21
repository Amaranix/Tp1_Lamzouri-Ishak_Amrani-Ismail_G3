# Rapport de TP6 : conteneuriser l'API et la déployer avec Docker Compose

Binôme : **Ishak Lamzouri** (@inazuma2004) et **Ismail Amrani** (@Amaranix), groupe 3   Date : **30/11/2026**

Poste : Windows 11, Docker 29.1.3, Docker Compose v2.40.3, image de base `python:3.12-slim`.
Dossier : `tp6-docker/` du dépôt SentimentApp, tag `tp6`.

**Point de départ.** Le dépôt du TP5 (MLflow et DVC) n'avait pas d'API ; le kit attend `api/main.py`,
`api/model.py` et `models/model.joblib`. Nous avons donc écrit l'API minimale attendue (`GET /health`,
`POST /predict`, texte vide refusé en 422) et `src/train.py`, qui reprend le pipeline et le découpage du
TP5 (TF-IDF (1,2) + régression logistique, graine 42, test stratifié de 25 %) sur les avis positifs et
négatifs du jeu de démonstration : 101 avis d'entraînement, 34 de test, **F1 macro 0,911**.
Pourquoi sans la classe « neutre » : le modèle 3 classes du TP5 répondait « neutre » (0,41) à l'avis
positif du test de réception, et le modèle binaire des TP 1 à 4 répondait « positive » à l'avis
négatif (« lamentable », « déçu » absents de son vocabulaire).

## 1. Mesures

| Mesure | Valeur | Contrôle |
|---|---|---|
| Contexte envoyé à Docker, build v1 sans .dockerignore | **129,63 kB** | T3 |
| Contexte envoyé à Docker, build v1 avec .dockerignore | **1,46 kB** | T3 |
| Fichier .env visible dans l'image v1 construite sans .dockerignore (oui/non) | **oui** (ainsi que `models/`, `tests/`, `.pytest_cache`) | T3 |
| Taille de l'image v1 | **707 Mo** (couche `RUN pip install` : 373 Mo) | T4 |
| Temps de build v1 à froid (s) | **68 s** | T4 |
| Temps de build v1 après modification de api/main.py (s) | **57,8 s** (sans modification : 2,5 s) | T4 |
| Taille de l'image v2 | **557 Mo** | T5 |
| Temps de build v2 à froid (s) | **48,2 s** | T5 |
| Temps de build v2 après modification de api/main.py (s) | **2,1 s**, installation marquée `CACHED` | T5 |
| Temps de build v2 après modification de requirements.txt (s) | **47,4 s** (installation refaite) | T5 |
| Taille de l'image v3 (multi-étapes) | construite en **51 s** sous Windows. **133 391 806 octets** sur GitHub Actions (voir la comparaison ci-dessous) | T7 |

Notre contexte sans `.dockerignore` est petit (130 kB) parce que notre environnement virtuel n'est
pas dans le dossier du TP : il est dans `../tp5-mlflow-dvc/.venv`. Le défaut de la v1 est quand même
visible : `ls -a /app` dans l'image montre `.env` et le modèle.

Sur le même [runner Linux de validation](https://github.com/Amaranix/Tp1_Lamzouri-Ishak_Amrani-Ismail_G3/actions/runs/46483460053), la taille de contenu rapportée par `docker image inspect` est de **129 461 101 octets** pour v2 et **133 391 806 octets** pour v3. La mesure Windows de 557 Mo est la colonne `DISK USAGE`, qui inclut l’espace occupé localement.

**Conteneur lancé à la main (T6)**, avec `-v <dossier models>:/models:ro` :

```
{"status":"ok","model_loaded":true}
{"label":"positif","confidence":0.5801}
INFO:     Modèle chargé depuis /models/model.joblib
INFO:     Application startup complete.
uid=10001(appuser) gid=10001(appuser) groups=10001(appuser)
healthy
```

Pannes reproduites :

- sans volume : `FileNotFoundError: [Errno 2] No such file or directory: '/models/model.joblib'` puis
  `ERROR:    Application startup failed. Exiting.` ;
- `--host 127.0.0.1` dans le conteneur, publié sur 8001 : `curl http://localhost:8001/health` échoue
  (code curl 52, réponse vide) alors que le conteneur tourne.

## 2. Test de réception

Tests automatiques (`pytest -q`, depuis `tp6-docker/`) :

```
.........................                                                [100%]
25 passed in 5.45s
```

La construction de la pile sous Windows a saturé le disque après la relance de Docker Desktop. Nous avons exécuté la réception avec un moteur Docker Linux dans [GitHub Actions](https://github.com/Amaranix/Tp1_Lamzouri-Ishak_Amrani-Ismail_G3/actions/runs/46483460053). La suite de conformité y a donné `25 passed, 1 warning in 2.11s`.

Sortie complète de `python scripts/smoke_test.py` :

~~~text
== Test de réception TP6 ==
1) Démarrage : docker compose up -d --wait --wait-timeout 180 --build
  [OK    ] docker compose up --wait (services healthy)
2) API
  [OK    ] GET /health répond 200 (code 200)
  [OK    ] le modèle est chargé ({"status":"ok","model_loaded":true})
  [OK    ] POST /predict avis positif ({"label":"positif","confidence":0.5801})
  [OK    ] POST /predict avis négatif ({"label":"negatif","confidence":0.6531})
  [OK    ] POST /predict texte vide refusé (422) (code 422)
3) Interface
  [OK    ] Streamlit répond (/_stcore/health) (code 200)
4) Hygiène de l'image
  [OK    ] l'API ne tourne pas en root (uid 10001)
  [OK    ] aucun .env dans l'image

5) Arrêt : docker compose down

Résultat : 9/9 vérifications réussies
~~~

Les services API et Streamlit répondent sur leurs contrôles de santé. L’API tourne avec l’UID 10001. Le test vérifie l’absence de `.env` dans `/app`. Le Dockerfile final copie le code de l’API et l’environnement Python construit dans la première étape.

**Profil `tracking` (T11).** Sans profil, Compose liste seulement `api` et `ui`. Avec le profil activé, MLflow répond HTTP 200. Le volume nommé persiste après `docker compose --profile tracking down`.

~~~text
MLflow : HTTP 200
sentiment-app_mlflow-data
~~~


## 3. Réponses aux questions

1. **Cache.** Docker réutilise une couche tant que son instruction et ses entrées sont identiques ; dès
   qu'une couche change, toutes les suivantes sont refaites. En v1, `COPY . .` précède `RUN pip install` :
   un commentaire dans `api/main.py` change la copie, donc l'installation est refaite (57,8 s au lieu de
   2,5 s). En v2, `COPY requirements.txt` puis `RUN pip install` viennent avant `COPY api` : modifier le
   code n'invalide que la dernière copie (2,1 s, installation `CACHED`). Si l'on modifie
   `requirements.txt`, la couche d'installation et les suivantes sont invalidées : l'installation est
   refaite (47,4 s), ce qui est voulu.

2. **Réseau.** (a) Dans le conteneur, `127.0.0.1` désigne le conteneur lui-même : la connexion venue de
   l'hôte par le port publié arrive sur l'interface réseau du conteneur, pas sur sa boucle locale. Avec
   `--host 127.0.0.1`, notre appel sur le port 8001 a échoué alors que le conteneur tournait ; il faut
   `0.0.0.0`. Sur le poste, client et serveur partagent la même boucle locale, d'où `127.0.0.1`.
   (b) Dans le conteneur `ui`, `localhost` désigne le conteneur de l'interface. Compose met les services
   sur le réseau `backend` et les rend joignables par leur nom : `http://api:8000`.

3. **Multi-étapes.** Sur le même runner Linux, v3 représente 133,39 Mo de contenu Docker, contre 129,46 Mo pour v2, soit environ 3 % de plus. La couche d’installation des dépendances pesait 373 Mo sur disque lors des mesures Windows. Les roues de scikit-learn, SciPy et NumPy fournissent déjà du code compilé. Les deux étapes sont particulièrement utiles quand la construction nécessite un compilateur, des en-têtes ou des outils comme Node.js. L’image finale peut se limiter alors aux fichiers nécessaires à l’exécution.

4. **Modèle.** Avantages du volume : on change de modèle sans reconstruire ni republier l'image (une seule
   image pour plusieurs modèles) ; l'image reste petite et ne contient pas un artefact qui ne relève pas de
   Git. Inconvénients : l'image ne démarre pas seule (panne « modèle absent » reproduite en T6), et le lien
   entre la version du code et celle du modèle n'est plus garanti par l'image. On l'embarquerait en
   production quand on veut une image immuable et autonome : déploiement sur un orchestrateur sans disque
   partagé, retour arrière à une version précise code + modèle, audit de ce qui a tourné.

5. **Hygiène et secrets.** Observé en T3 : (1) `.env` copié dans l'image, donc lisible par quiconque obtient
   l'image (`docker run ... ls -a /app`) ; (2) le modèle `.joblib`, les tests et le cache pytest copiés
   aussi : image plus lourde, et un modèle diffusé avec l'image alors qu'il doit être fourni à part. Avec un
   environnement virtuel dans le dossier, il serait parti dans le contexte et dans l'image. Une clé d'API se
   fournit à l'exécution, jamais dans le Dockerfile (`ENV`, `ARG` restent lisibles dans `docker history`) :
   `env_file: .env` (ignoré par Git), ou un secret Compose monté en fichier (`secrets:`), ou le gestionnaire de
   secrets de l'orchestrateur ; dans la CI, un secret GitHub Actions.

## 4. Difficultés rencontrées

| Symptôme (message exact) | Cause | Correction |
|---|---|---|
| `KeyError: 'confidence'` dans `tests/test_api.py` | pytest importait le paquet `api` du TP 1 à la racine du dépôt (`pytest.ini` avec `pythonpath = .`) | `pytest.ini` propre au dossier `tp6-docker/` |
| L'avis positif du test de réception classé `neutre` (0,41) | modèle 3 classes du TP5, la classe neutre domine | modèle binaire positif/négatif, même pipeline que le TP5 (`src/train.py`, F1 0,911) |
| `docker compose up` impossible sur le port 8501 | le port est occupé par l'interface d'un autre projet | `UI_PORT=8502` dans `.env` : configuration changée sans toucher l'image (O4) |
| `docker image ls` et `docker version` ne répondent plus (délai dépassé) après la construction de la v3 | disque presque plein (3,5 Go libres sur C:) : le disque virtuel de Docker a grossi avec les images v1, v2 et v3 | Docker Desktop relancé. La construction locale a de nouveau saturé C:. Réception exécutée sur GitHub Actions. Seul le cache de téléchargement de pip a été vidé sur le poste |
| Requête MLflow lors de la première validation : `curl: (56) Recv failure: Connection reset by peer` | service encore en démarrage | contrôle HTTP relancé pendant le démarrage du service |

## 5. Extension (facultative) : image autonome

Réalisée le 06/12/2026 : [`Dockerfile.autonome`](../Dockerfile.autonome) part de `sentiment-api:tp6` et
**embarque** le modèle, qui appartient à `appuser`.

**Première tentative**, une copie directe dans le Dockerfile :

```dockerfile
FROM sentiment-api:tp6
COPY --chown=appuser:appuser models/model.joblib /models/model.joblib
```

```
ERROR: failed to build: failed to solve: failed to compute cache key: failed to calculate checksum of ref …: "/models/model.joblib": not found
```

Cause : notre `.dockerignore` exclut `models/`. Le fichier existe sur le disque, mais il n'est jamais
envoyé au moteur Docker, si bien que `COPY` ne le trouve pas dans le contexte.

**Correction, sans retirer `models/` du `.dockerignore`** : le modèle arrive par un **second contexte de
construction nommé**. Le `.dockerignore` ne s'applique qu'au contexte principal (`.`), qui reste
aussi petit et propre qu'avant.

```dockerfile
FROM sentiment-api:tp6
COPY --from=modele --chown=appuser:appuser model.joblib /models/model.joblib
```

```powershell
docker build -f Dockerfile.autonome --build-context modele=./models -t sentiment-api:autonome .
docker run -d --name autonome -p 8002:8000 sentiment-api:autonome      # aucun -v
```

Vérification, sans aucun volume (`docker inspect` : 0 montage) :

```
{"status":"ok","model_loaded":true}                       GET  /health
{"label":"negatif","confidence":0.6531}                   POST /predict « Service client lamentable je suis très déçu »
-rwxr-xr-x 1 appuser appuser 7492 … /models/model.joblib  docker exec autonome ls -l /models/model.joblib
uid=10001(appuser) gid=10001(appuser)                     docker exec autonome id
health=healthy volumes=0                                  docker inspect autonome
```

L'image ne prend que 7,5 ko de plus que `sentiment-api:tp6`. Elle illustre le cas de production
décrit à la question 4 : une image immuable qui démarre seule, au prix d'une reconstruction à
chaque nouveau modèle.

## 6. Répartition du travail

| Membre | Contributions |
|---|---|
| Ishak Lamzouri | API et modèle de départ, Dockerfile v1, v2 et v3, mesures T3 à T7, pannes du T6 |
| Ismail Amrani | `docker-compose.yml` (services `api`, `ui`, profil `tracking`), configuration `.env`, rapport et réponses aux questions |

## Revalidation sous Windows le 7 décembre 2026

Les 25 tests de conformité et les 9 vérifications de réception sont passés avec Docker Desktop 29.1.3 et Compose v2.40.3. Le premier lancement a échoué sur l’image Streamlit locale avec `unable to find user appuser: no matching entries in passwd file`. La reconstruction à partir des Dockerfiles du dépôt a rendu les deux services sains. L’API testée sur le port 18066 a renvoyé les deux classes attendues et HTTP 422 pour un texte vide. Streamlit a répondu HTTP 200 sur le port 18566. Le processus API utilisait l’UID 10001 et `/app` ne contenait ni `.env` ni `.venv`.

`MODEL_PATH` peut aussi être défini dans la configuration Compose ou dans l’environnement. Le fichier secondaire doit être présent dans le dossier `models/` monté en lecture seule.
Un deuxième passage a donné 9/9 avec `MODEL_PATH=/models/verification.joblib` et le niveau de log `warning`, en réutilisant les images construites.
L’image autonome reconstruite a répondu HTTP 200 depuis l’hôte. Le conteneur avait zéro montage et `/models/model.joblib` appartenait à `appuser:appuser`.
Le profil `tracking` a également renvoyé HTTP 200 depuis l’hôte. Le volume nommé était toujours présent après `docker compose --profile tracking down`.

Le rebuild v2 après modification d’un commentaire a pris 6,73 s au premier passage Windows, puis 2,67 s et 1,91 s lors de deux passages supplémentaires. BuildKit a indiqué `CACHED` pour `RUN pip install -r requirements.txt` à chaque fois. Le moteur a mesuré 129 457 816 octets pour v2 et 133 406 011 pour v3.
