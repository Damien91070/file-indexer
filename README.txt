# File Indexer 2.4.14

English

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
Windows x64, Python 3.12.10, VLC 3.0.23 et Inno Setup 7.1.1. Exécutez Installer.cmd, Compiler.cmd puis Build-Setup.cmd. Les distributions et empreintes SHA-256 sont dans release/. Voir l'environnement de compilation.

## Statut
La compilation CI Windows de la V2.4.7 a réussi ; le mainteneur confirme les tests de l'installateur et du portable. La publication reste soumise aux derniers contrôles.

## Licence et développement
GNU AGPL-3.0-only ; voir LICENSE. Les composants tiers conservent leurs licences : THIRD_PARTY.md. Développé et maintenu par Damien91070 avec l'assistance de ChatGPT (OpenAI). Les modifications sont soumises à la revue et aux tests du mainteneur.

Sécurité · Historique

--- English ---

# File Indexer 2.4.9

Français

File Indexer is a Windows x64 application for searching local folders, NAS shares and accessible network drives. Indexing runs locally using SQLite FTS5, without cloud indexing or subscriptions.

## Features
- Search by filename or optionally indexed document content.
- SHA-256 duplicate detection with filters and optional metadata-based hash cache; no automatic deletion.
- Preview PDF, images, text, Office and OpenDocument files.
- Embedded LibVLC audio and video playback.
- Optional LibreOffice PDF rendering for improved Office fidelity; legacy DOC/XLS/PPT require LibreOffice.
- French and English interface, configurable storage and video decoding.

## Installation and use
Download the installer or portable ZIP from GitHub Releases when available. No separate Python or VLC installation is required. Extract the portable archive locally and keep all files together. Portable mode also uses local user data.

Choose an accessible folder, select Index / Refresh, then search. Content indexing is opt-in. Keep the SQLite database on a local disk. For duplicate detection, disable the optional hash cache to reread files. Built-in Office previews are simplified; spreadsheets display up to 200 rows and 30 columns per sheet. LibreOffice conversion uses a temporary local copy, separate profile and 25-second timeout, with built-in fallback where supported.

Uninstall preserves user data. Optional GitHub update checks require internet access; automatic installer execution is disabled. New releases trigger a notification with manual GitHub navigation.

## Build
Windows x64, Python 3.12.10, VLC 3.0.23 and Inno Setup 7.1.1. Run Installer.cmd, Compiler.cmd and Build-Setup.cmd. Outputs and SHA-256 checksums are in release/. See build environment.

## Project status
Version 2.4.7 has passed the Windows CI build; the maintainer reports successful installer and portable tests. Public distribution is subject to the remaining release checks.

## License and development
GNU AGPL-3.0-only; see LICENSE. Third-party components retain their own licenses; see THIRD_PARTY.md. Developed and maintained by Damien91070 with assistance from OpenAI ChatGPT. Changes are subject to maintainer review and testing.

Security · Changelog
