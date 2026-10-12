# Bilan Semaine 3 : Seuil d'incertitude et arbitrage opérationnel

1. **Seuil retenu :** Nous retenons un seuil d'incertitude de **0,60** (60 % de confiance maximale), en dessous duquel le modèle refuse d'attribuer une classe tranchée et renvoie le statut « à vérifier ».
2. **Effet chiffré :** Sur le jeu de test de démonstration (58 avis), ce réglage renvoie exactement 22 avis (soit 37,9 % du flux) vers les agents humains, automatisant ainsi de façon sécurisée les 62,1 % d'avis dont le sentiment est franc.
3. **Justification de l'arbitrage métier :** Ce compromis est optimal pour l'équipe relation client car il évite de noyer les conseillers sous des volumes ingérables (ce qui arriverait à 70 % ou 75 % où plus des trois quarts du flux sont renvoyés) tout en empêchant qu'un client très insatisfait mais formulé de manière ambiguë ne soit classé par erreur comme positif.
