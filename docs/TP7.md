# TP7 · Interroger le cours avec le RAG local

Le routeur `/v1/rag` de `api.main` utilise Ollama pour la génération, Granite pour les embeddings et ChromaDB pour l’index persistant. Le corpus contient les supports du kit et les énoncés des TP1 à TP6. Les routes de sentiment utilisent toujours leur propre modèle.

## Préparer l’environnement

Depuis la racine de `sentiment-app`, activez le venv du projet. Ollama doit tourner sur la machine.

```powershell
. .\.venv\Scripts\Activate.ps1
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-rag.txt
ollama pull qwen2.5:3b
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('ibm-granite/granite-embedding-107m-multilingual')"
```

Ajoutez les variables de `.env.rag.example` à votre `.env` local. Si besoin, utilisez le modèle de repli prévu dans le sujet avec `ollama pull llama3.2:1b` et `LLM_MODEL=llama3.2:1b`. `RAG_ENABLED=1` active le RAG dans l’API principale. Le modèle de sentiment doit être disponible dans `models/sentiment.joblib`, comme indiqué dans le README.

## Exécuter les contrôles

```powershell
python verif_tp7.py
python scripts/t1_appel.py
python scripts/t2_json.py
python scripts/t3_similarites.py
python -m rag.ingest
python scripts/t5_recherche.py "Quelle commande télécharge le modèle de langage ?" TP7
python -m rag.eval --recherche
python -m rag.eval
python -m pytest -q
```

Démarrez l’API sur la boucle locale avec `python -m uvicorn api.main:app --port 8000`. Dans un deuxième terminal, chargez `outils_tp7.ps1` et utilisez les commandes fournies.

```powershell
. .\outils_tp7.ps1
Get-RagStats
Ask-Rag "Quelle commande télécharge le modèle de langage ?" -Brut
```

La documentation interactive est accessible à `http://127.0.0.1:8000/docs`. Les routes sont `POST /v1/rag/ask`, `GET /v1/rag/stats` et `POST /v1/rag/ingest`. L’application `api.rag_main:app` permet d’utiliser les mêmes routes indépendamment du classifieur de sentiment.

Si le port 8000 est occupé, utilisez `--port 18077`. Dans le terminal client, définissez `$env:API_URL = 'http://127.0.0.1:18077'` avant de charger les fonctions PowerShell.

Pour le contrôle T8, utilisez une copie du corpus et un dossier Chroma dédié à l’essai. Le fichier de test reste dans `pieges/`. L’ingestion retire par défaut les commentaires HTML et répercute la suppression d’un fichier à chaque réingestion.
