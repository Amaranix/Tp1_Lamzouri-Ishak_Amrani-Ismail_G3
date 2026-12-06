# TP6 — Déployer SentimentApp avec Docker Compose

Le [rapport du binôme](docs/RAPPORT_TP6.md) rassemble les mesures des trois images, les contrôles et les réponses aux questions. Les Dockerfiles intermédiaires se trouvent dans [etapes/](etapes/).

## Reproduire le test de réception

Depuis la racine du dépôt, avec Docker Desktop en cours d’exécution sous Windows :

~~~powershell
Set-Location tp6-docker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m src.train
python -m pytest -q
python scripts/smoke_test.py
~~~

Le test démarre l’API et Streamlit, exécute les neuf vérifications, puis arrête la pile. Le modèle est généré dans `models/model.joblib`. Si un autre service occupe le port 8000 ou 8501, ajustez `API_PORT` ou `UI_PORT` dans le fichier local `.env`.

Pour utiliser l’application, lancez `docker compose up -d --wait` et ouvrez `http://localhost:8501` avec les ports par défaut. Pour démarrer aussi MLflow, lancez `docker compose --profile tracking up -d`. Arrêtez la pile avec `docker compose --profile tracking down`.

## Bonus : image autonome

`Dockerfile.autonome` embarque le modèle : l'image démarre sans volume. Le modèle passe par un second
contexte de construction, car le `.dockerignore` exclut `models/` du contexte principal.

~~~powershell
docker compose build api
docker build -f Dockerfile.autonome --build-context modele=./models -t sentiment-api:autonome .
docker run -p 8002:8000 sentiment-api:autonome
~~~
