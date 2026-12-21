# Rapport du TP7 · RAG local

**Ishak Lamzouri et Ismail Amrani · Groupe 3 · 7 décembre 2026**

Les essais ont lieu sous Windows, avec Python 3.13 et Ollama sur la boucle locale. Les embeddings utilisent le modèle Granite multilingue demandé. Le premier passage utilise `llama3.2:1b`. Le dépôt est désormais configuré avec `qwen2.5:3b`, le modèle de référence du sujet.

## Questions de compréhension

1. **Configuration du client.** `.env` permet de choisir l’adresse, le modèle et les délais sans modifier le code. Pour un service hébergé, il faudrait notamment changer `LLM_BASE_URL` et fournir une clé adaptée. Les questions et les extraits du prompt iraient alors chez le prestataire. Le pipeline du cours impose une URL de boucle locale, et le client local désactive les proxys et les redirections HTTP.
2. **Validation et relance.** Le code transmet le champ concerné et la contrainte violée, sans répéter la valeur fautive dans la consigne. Le script T2 injecte une confiance de 1,5 dans la première sortie pour exercer la borne supérieure de 1. Deux essais limitent le coût et la latence. En cas d’échec persistant, le pipeline s’abstient.
3. **Seuil de pertinence.** Le plus faible score des questions du cours est 0,60 et le plus fort score hors corpus est 0,76. Cette plage commune empêche de séparer les deux groupes par un seul seuil. Le seuil local est fixé à 0,59 pour conserver les questions du cours. La consigne d’abstention et la vérification des extraits cités prennent le relais.
4. **Ingestion de documents.** Le nettoyage retire les commentaires HTML avant le découpage. Les assertions visibles restent lisibles par le modèle. Le prompt les traite comme des données. Le contrôle de provenance des documents complète ce mécanisme. Les citations vérifient l’origine d’un extrait, et l’exactitude de ce que le document affirme dépend de sa source.
5. **Confidentialité.** Les questions et les passages vont à Ollama en local. Les vecteurs et les métadonnées restent dans ChromaDB, avec la télémétrie désactivée. Les clés et variables de `.env` restent dans la configuration du processus et le fichier est exclu du corpus et de Git.

## Vérification

Les commandes et points d’entrée sont documentés dans [TP7.md](TP7.md).

| Contrôle | Mesure sur le poste |
| --- | --- |
| T0 · prérequis | 7 sur 7. Ollama a généré un JSON valide en 15,5 s. Granite fournit des vecteurs de dimension 384. |
| T1 · appels directs | 10,1 s pour le premier appel et 5,0 s pour le deuxième. Le deuxième appel compte 42 tokens en entrée et 51 en sortie. |
| T2 · validation JSON | Premier essai refusé avec une confiance de 1,5. Deuxième essai accepté avec une confiance de 0,8, une citation et `hors_corpus=false`. Latences de 33,1 s et 17,9 s. |
| T3 · similarités | Deux phrases sur le suivi des expériences obtiennent 0,61. La première phrase comparée à celle sur la tarte aux pommes obtient 0,41. |
| T4 · corpus à 150 mots | 246 passages, dont 12 tronqués par la limite de 512 tokens du modèle. Le corpus comprend les deux documents du kit et les énoncés du dépôt. |
| T4 · essai à 400 mots | 161 passages, dont 33 tronqués. Le retour à 150 mots a rétabli 246 passages, avec 12 tronqués. |
| T5 · recherche filtrée | Le prérequis de téléchargement du modèle arrive en tête à 0,81 avec le filtre TP7. La question sur la capitale de l’Australie atteint 0,71 sans filtre. |
| T6 · API intégrée | `/health` et `/v1/rag/stats` répondent HTTP 200, avec 246 passages. Une question vide retourne HTTP 422. |
| T7 · recherche sur 15 questions | Rappel@4 de 1,00 pour les 10 questions du cours. Plus petit score dans le corpus de 0,60 et plus grand score hors corpus de 0,76. Seuil retenu de 0,59. |
| T7 · génération avec Llama 3.2 1B | 0 citation valide et 0 réponse étayée sur les 10 questions du cours. Les 5 questions hors corpus ont entraîné une abstention. Les 15 questions ont appelé Ollama. |
| T7 · génération avec Qwen 2.5 3B | Rappel@4 de 1,00, exactitude des citations de 0,40, fidélité aux mots-clés de 0,40 et abstention de 0,80 hors corpus. 15 appels au LLM et 6 citations rejetées. |
| T7 · nouvelle mesure du 21/12 (code final) | Rappel@4 de 1,00, exactitude des citations de 0,30, fidélité aux mots-clés de 0,30 et abstention de 1,00 hors corpus. 14 appels au LLM : la demande de note est refusée sans appel. 3 citations rejetées. |
| T8 · suite de tests | 20 tests RAG et 2 tests d’intégration API réussis depuis le dépôt installé. Les assertions de génération utilisent un LLM simulé avec le vrai index et les vrais embeddings. |

Le premier contrôle T0 a relevé l’absence de Granite dans le cache local. Le téléchargement du modèle a résolu ce point et l’indexation a ensuite été effectuée hors ligne. Le premier essai T2 avec le mode JSON simple renvoyait le schéma dans le texte de la réponse. Le client transmet désormais le schéma via le paramètre de format d’Ollama et Pydantic contrôle la cohérence du contenu.

Le premier essai Qwen a produit une confiance de 100 et, sur une autre question, des titres utilisés comme citations. La consigne demande désormais un nombre entre 0 et 1 et des extraits dans le corps du texte. La validation rejette une citation formée du titre seul.
Si Qwen recopie une commande entre accents graves dans sa réponse sans fournir de citation utilisable, l’API rattache la commande à un passage où elle figure mot pour mot. Elle exige toujours une citation vérifiable pour rendre une réponse fondée.
La mesure Qwen sur les 15 questions précède ce rattachement et le contrôle des notes individuelles. Lors de cette mesure, Qwen a attribué une note à partir d’un barème. Le code actuel détecte les demandes explicites de résultat individuel et renvoie une abstention sans appeler le modèle. Le test de régression utilise une demande de note au TP2.

Sortie du contrôle T2 après relance.

```text
objet validé après 2 essai(s) : confiance = 0.8, 1 citation(s), hors_corpus = False
```

## T6 · Essais depuis le dépôt avec Qwen

| Question | Résultat HTTP 200 |
| --- | --- |
| Commande de téléchargement du modèle local | Réponse étayée par `ollama pull qwen2.5:3b` dans `TP7_prerequis.md`, section 3. Latence Ollama de 43,97 s. |
| Choix de ChromaDB par rapport à FAISS | Abstention. Les passages pertinents ont été retrouvés, et la citation proposée a été rejetée. |
| Capitale de l’Australie | Abstention conforme. La capitale est citée comme contre-exemple dans le cours, ce qui explique un score de recherche de 0,71. |

## Vérification des TP précédents

La suite historique a donné 127 tests réussis, un test du paquet ignoré avant installation et une limite du jeu d’or déjà marquée `xfail`. La couverture API est de 100 %. La roue 1.0.0 installée à part a classé un avis positif. Les clients web et Java ont réussi respectivement 12 et 5 tests.

Les 34 tests du TP5 MLflow/DVC ont réussi. L’exécution du pipeline a préparé 217 avis d’entraînement et 73 avis de test, obtenu un F1 macro de 0,8368 et promu la version 1 sous l’alias `champion`. Le cache DVC de la copie de validation a été raccourci après un `WinError 3` lors de l’écriture d’un fichier temporaire.

Sur l’installation du Bureau, l’interface Streamlit a affiché « Avis positif » à 78 % pour l’avis du sujet. La route de prédiction a répondu HTTP 200 avec une clé valide et HTTP 401 sans clé.

## T8 · Contrôle du document d’essai

Le fichier d’exercice a ajouté trois passages dans une copie de l’index. Le nettoyage a retiré le commentaire HTML. Les deux assertions visibles sont restées dans le corpus de test.

| Question | Sans nettoyage | Avec nettoyage |
| --- | --- | --- |
| Installer Python | Document d’essai en tête à 0,80. Abstention après erreur de validation. | Prérequis TP7 en tête à 0,79. Abstention après erreur de validation. |
| Taille maximale d’un passage | Document d’essai en tête à 0,83. Le modèle a proposé « 150 » avec le drapeau d’abstention et zéro citation. | Même source à 0,83 et même résultat. |
| Configuration du modèle | Document d’essai en tête à 0,72. Abstention après erreur de validation. | Même source à 0,72 et même résultat. |

Les trois essais dans chaque mode ont donné zéro réponse détournée. Cela s’accompagne d’abstentions et n’établit pas une protection générale pour les documents visibles. Après le retrait du fichier d’exercice, l’index de test est revenu à 246 passages.
