# Rapport de TP6 : conteneuriser l'API et la déployer avec Docker Compose

Binôme : **Ishak Lamzouri** (@inazuma2004) et **Ismail Amrani** (@Amaranix), groupe 3   Date : **30/11/2026**

Poste : Windows 11, Docker 29.1.3, Docker Compose v2.40.3, image de base `python:3.12-slim`.
Dossier : `tp6-docker/` du dépôt des TP, branche `tp6-docker`, tag `tp6`.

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
| Taille de l'image v3 (multi-étapes) | construite en **51 s** ; taille non relevée (voir difficultés) | T7 |

Notre contexte sans `.dockerignore` est petit (130 kB) parce que notre environnement virtuel n'est
pas dans le dossier du TP : il est dans `../tp5-mlflow-dvc/.venv`. Le défaut de la v1 est quand même
visible : `ls -a /app` dans l'image montre `.env` et le modèle.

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

`python scripts/smoke_test.py` : **pas encore exécuté**. Le démon Docker a cessé de répondre juste après
la construction de la v3 (voir difficultés). La pile Compose est écrite et validée par les tests de
conformité ; la sortie du test de réception sera ajoutée ici dès que Docker répondra.

```
(à compléter avec la sortie de python scripts/smoke_test.py)
```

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

3. **Multi-étapes.** La v2 fait 557 Mo ; la v3 n'a pas pu être pesée (Docker bloqué). L'essentiel de
   l'image vient des dépendances, pas du code : la seule couche `pip install` pèse 373 Mo (scikit-learn,
   SciPy, NumPy), contre 147 kB pour notre code. Comme ces paquets sont des roues précompilées, la
   première étape n'installe aucun compilateur : il n'y a rien à laisser derrière, et la v3 ne peut pas être
   nettement plus petite. Les deux étapes réduisent fortement la taille quand la construction a besoin
   d'outils lourds qui ne servent pas à l'exécution : `gcc` et les en-têtes pour compiler une dépendance
   sans roue, ou Node.js pour construire une interface web.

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
| `docker image ls` et `docker version` ne répondent plus (délai dépassé) après la construction de la v3 | disque presque plein (3,5 Go libres sur C:) : le disque virtuel de Docker a grossi avec les images v1, v2 et v3 | pas de nettoyage des images (décision du binôme) ; T8 à T12 à relancer après redémarrage de Docker Desktop |
| `docker image prune -f` non exécuté | images d'autres projets à conserver | anciennes images gardées |

## 5. Extension (facultative)

Non réalisée.

## 6. Répartition du travail

| Membre | Contributions |
|---|---|
| Ishak Lamzouri | API et modèle de départ, Dockerfile v1, v2 et v3, mesures T3 à T7, pannes du T6 |
| Ismail Amrani | `docker-compose.yml` (services `api`, `ui`, profil `tracking`), configuration `.env`, rapport et réponses aux questions |
