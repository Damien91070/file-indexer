# File Indexer 2.4.14

[English](README.md)

File Indexer est un logiciel Windows x64 de recherche dans les dossiers locaux, les partages NAS et les lecteurs réseau accessibles. L'indexation SQLite FTS5 fonctionne localement, sans indexation cloud ni abonnement.

## Nouveautés de la v2.4.14

- Triez tous les résultats avant pagination. Dans **Réglages → Affichage**, choisissez de 1 à 20 000 lignes par page.
- Filtrez par période avec le calendrier et par taille minimale en octets, Ko, Mo, Go ou To.
- Faites glisser les bordures des en-têtes pour régler les colonnes et la hauteur des lignes.

**Suppression définitive** — Sélectionnez les fichiers de la page avec Ctrl ou Maj, appuyez sur Suppr et vérifiez les chemins avant de saisir `SUPPRIMER`. Les fichiers sont supprimés du disque ou du NAS sans passer par la corbeille Windows. La récupération sur un partage dépend de sa configuration.

Cette version est distribuée sous forme de code source uniquement. Consultez la section Compilation et le [bilan des tests](VALIDATION.md).

## Fonctionnalités
- Recherche par nom ou dans le contenu des documents (indexation facultative).
- Détection des doublons SHA-256, filtres et cache facultatif basé sur les métadonnées ; aucune suppression automatique.
- Aperçus PDF, images, texte, Office et OpenDocument.
- Lecture audio et vidéo intégrée avec LibVLC.
- Rendu PDF facultatif via LibreOffice pour une meilleure fidélité ; les anciens formats DOC/XLS/PPT nécessitent LibreOffice.
- Interface française et anglaise, stockage et décodage vidéo configurables.

## Installation et utilisation
Compilez l’application localement en suivant les instructions ci-dessous.

Sélectionnez un dossier accessible, cliquez sur Indexer / Actualiser, puis recherchez. L'indexation du contenu est facultative. Conservez la base SQLite sur un disque local. Pour relire les fichiers lors de la recherche de doublons, désactivez le cache facultatif. Les aperçus Office natifs sont simplifiés ; les feuilles affichent jusqu'à 200 lignes et 30 colonnes. LibreOffice utilise une copie locale temporaire, un profil séparé et un délai maximal de 25 secondes, avec repli natif lorsque possible.

La désinstallation conserve les données utilisateur. La recherche facultative de mises à jour GitHub nécessite Internet ; l'exécution automatique des installateurs est désactivée. Une notification propose d'ouvrir GitHub lorsqu'une nouvelle version est disponible.

## Compilation
Windows x64, Python 3.12.10, VLC 3.0.23 et Inno Setup 7.1.1. Exécutez Installer.cmd, Compiler.cmd puis Build-Setup.cmd. Les distributions et empreintes SHA-256 sont dans release/. Voir [l'environnement de compilation](BUILD_ENVIRONMENT.md).

## Statut
La compilation CI Windows de la V2.4.7 a réussi ; le mainteneur confirme les tests de l'installateur et du portable. La publication reste soumise aux [derniers contrôles](RELEASE_CHECKLIST.md).

## Licence et développement
GNU AGPL-3.0-only ; voir [LICENSE](LICENSE). Les composants tiers conservent leurs licences : [THIRD_PARTY.md](THIRD_PARTY.md). Développé et maintenu par Damien91070 avec l'assistance de ChatGPT (OpenAI). Les modifications sont soumises à la revue et aux tests du mainteneur.

[Sécurité](SECURITY.md) · [Historique](CHANGELOG.md)

## Sources des composants tiers

Consultez [THIRD_PARTY_SOURCES.md](THIRD_PARTY_SOURCES.md)
pour les references des sources tierces et les informations
relatives a leur redistribution.
