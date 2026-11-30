# Semaine 5 : l'interface, notes du binôme

## 1. Pourquoi l'interface n'importe-t-elle jamais `predict()` ni le fichier `.joblib` ?

Streamlit délègue la prédiction à FastAPI via `ui/client.py`. FastAPI charge le modèle et applique les règles d’entrée et d’abstention. Le client affiche le résultat HTTP, et le modèle peut être remplacé côté serveur sans redéployer l’interface.

## 2. Que montre l'interface quand le modèle hésite, et pourquoi est-ce mieux qu'un verdict forcé ?

Dans le contrôle T31, « xqzvb wlkptr grombu » a affiché « Je ne sais pas : à faire vérifier par un humain », avec un score de **52 %**. Le texte contient des mots inconnus du modèle. Le message invite l’utilisateur à relire l’avis sans prendre le score pour un verdict fiable. [Contrôle T31](captures/tp5-t31-abstention.png)

## 3. Que voit l'utilisateur quand l'API tombe ? Et le fichier `data/avis_exemple.csv` : combien d'avis partent vers un humain ?

Après arrêt de FastAPI, l’interface a affiché « API injoignable : lancez d’abord uvicorn api.main:app ». Ce message correspond à une erreur de transport. Pour les espaces seuls, le serveur joignable a répondu 422 et l’interface a affiché « Texte refusé ». Dans `data/avis_exemple.csv`, un seul des six avis part vers un humain, « xqzvb wlkptr grombu ». Le lot a donné trois positifs, deux négatifs et un indéterminé, puis le téléchargement `resultats.csv` a réussi. [API arrêtée](captures/tp5-t32-injoignable.png) · [Lot CSV](captures/tp5-t33-lot.png)
