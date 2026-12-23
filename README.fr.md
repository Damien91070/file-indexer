# File Indexer 2.4.7

[English](README.md)

Recherche locale et réseau pour Windows x64, sans indexation cloud. Index SQLite FTS5, aperçu des documents, lecture multimédia LibVLC et détection de doublons SHA-256.

## Utilisation
Installez le Setup ou extrayez la version portable en conservant tous les fichiers. Python et VLC ne sont pas requis sur le poste cible. Sélectionnez un dossier, indexez-le puis recherchez par nom ou contenu (optionnel). Les doublons sont recherchés dans la racine actuellement indexée, avec filtres facultatifs. Le cache SHA-256 est facultatif et repose sur les métadonnées ; désactivez-le pour relire les fichiers. Aucune suppression automatique. Les réglages permettent de choisir la langue, le stockage local et les mises à jour GitHub. La version portable utilise également les données utilisateur locales.

## Compilation
Windows x64, Python 3.12, VLC x64 et Inno Setup 6 ou 7. Exécutez Installer.cmd, Compiler.cmd puis Build-Setup.cmd. Les fichiers de distribution et SHA-256 sont dans release/.

## Statut
Version candidate, redistribution publique non encore approuvée. Consultez THIRD_PARTY.md et RELEASE_CHECKLIST.md. Licence du projet retenue : AGPL-3.0-only. La conformité des licences tierces reste à valider.


Update installation / Installation des mises à jour: automatic execution is disabled in 2.4.7; manual release navigation remains available.

## Développement

Développé et maintenu par Damien91070 avec l’assistance de ChatGPT (OpenAI). Les modifications sont soumises à la revue et aux tests du mainteneur.

Office preview: choose built-in or optional installed LibreOffice (PDF). Built-in previews are simplified; spreadsheets show up to 200 rows and 30 columns per sheet. LibreOffice conversion uses a temporary local copy, a separate profile and a 25-second timeout; fallback to built-in on failure. Legacy DOC/XLS/PPT require LibreOffice. Content indexing is unchanged.

## License / Licence

Project license: GNU AGPL-3.0-only (https://www.gnu.org/licenses/agpl-3.0.html). Third-party components retain their own licenses.
