# File Indexer 2.4.14 — 27 décembre 2026

## Utilisation

Faire glisser la bordure entre deux en-têtes pour régler les colonnes, y compris Chemin. Faire glisser la limite entre deux numéros pour régler la hauteur commune des lignes. Les dimensions sont enregistrées à la fermeture. Affichage > Réinitialiser les dimensions restaure les valeurs par défaut.

Dans le tableau principal, sélectionner les lignes de la page avec Ctrl ou Maj puis utiliser Suppr ou le menu contextuel. Contrôler les chemins et saisir SUPPRIMER. Le programme demande à Windows de supprimer les fichiers du support réel, sans passer par la corbeille Windows. Une éventuelle corbeille SMB dépend de la configuration du serveur. Arrêter interrompt les fichiers suivants sans annuler les suppressions précédentes.

Les liens, les chemins hors racine et les fichiers dont la taille ou la date ont changé sont refusés. La comparaison de métadonnées ne détecte pas un remplacement de même taille et même date. Les fichiers absents ou en erreur restent dans l’index. En cas de coupure entre la suppression physique et la mise à jour SQL, réindexer après rétablissement du partage.

## Validation

- 28 tests automatisés réussis. Fichiers locaux temporaires pour les suppressions, annulation, sélection multiple, verrou, changement, erreur partielle et vérification de l’index plein texte. Aucune suppression de données utilisateur.
- 2 000 003 entrées simulées injectées dans le moteur, pauses désactivées, base réelle temporaire et contrôle d’intégrité réussi. Après optimisation, environ 136 secondes pour alimenter la base. Temps SQL par taille décroissante pour les pages 1, 201 et 401 de 5 000 lignes : 219, 312 et 422 ms. Ce test ne mesure pas le débit SMB.
- Contrôle de l’exécutable compilé réussi, 35 fichiers de documentation et licences vérifiés. Mise à niveau Windows depuis 2.4.13 vérifiée par empreinte. Lecture MP4 et navigation PDF vérifiées sur un partage réseau.
- Suppression physique sur le NAS confirmée par le mainteneur.
- Au moment de la publication, l’essai de 72 heures était en cours. La déconnexion SMB réelle en pleine indexation et la lecture de millions de fichiers physiques restent à tester.
