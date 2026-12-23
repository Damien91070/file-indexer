# File Indexer 2.4.7 — release candidate

Local and network file search for Windows x64, SQLite FTS5, document preview and embedded LibVLC. No cloud indexing or subscription. Optional GitHub update checks require internet access.

## Français
Télécharger le Setup depuis GitHub Releases (après publication), puis lancer l'assistant. Python et VLC ne sont pas nécessaires sur le poste cible. La version portable se décompresse dans un dossier local ; conserver tous ses fichiers. Choisir un dossier local ou un lecteur réseau accessible, cliquer sur Indexer / Actualiser, puis rechercher par nom ou contenu. Le contenu doit être indexé explicitement. Les réglages permettent de choisir la langue, les chemins de stockage, le décodage vidéo et les mises à jour. La base SQLite doit de préférence rester sur un disque local. La désinstallation conserve les données utilisateur. L’installation automatique est suspendue en attendant la signature indépendante des releases.

## English
Download the Setup from GitHub Releases once published and run the wizard. No system Python or VLC is required. Extract the portable archive locally and keep all files together. Choose a local folder or accessible network drive, click Index / Refresh, then search by name or content. Content indexing is opt-in. Settings control language, storage, video decoding and updates. Keep the SQLite database on a local disk. Uninstall preserves user data. Automatic installation is suspended pending independent release signing.

## Build / Compilation
Windows x64, Python 3.12 x64, VLC x64 and Inno Setup 6 or 7. Run Installer.cmd, Compiler.cmd, Build-Setup.cmd. The last script creates the installer, portable ZIP and SHA-256 files in release/. GitHub Actions builds artifacts manually without publishing. Publish matching installer and checksum assets only after validation. Do not commit local databases, logs or credentials. See THIRD_PARTY.md before distributing binaries.

## Release status / État
Development candidate, not yet approved for public redistribution. The maintainer has selected AGPL-3.0-only; third-party compliance remains pending. Test clean installation, document/media previews, upgrade, automatic update and uninstall on Windows before publication.

[Documentation française](README.fr.md) · [Publication checklist](RELEASE_CHECKLIST.md) · [Security](SECURITY.md)


Update installation / Installation des mises à jour: automatic execution is disabled in 2.4.7; manual release navigation remains available.

## Development

Developed and maintained by Damien91070 with assistance from OpenAI ChatGPT. Changes are subject to maintainer review and testing.

To record the exact tested Windows dependencies, run `.venv\Scripts\python.exe -m pip freeze > requirements-lock.txt` after validating the build. Do not treat untested versions as a validated lock.

Office preview: choose built-in or optional installed LibreOffice (PDF). Built-in previews are simplified; spreadsheets show up to 200 rows and 30 columns per sheet. LibreOffice conversion uses a temporary local copy, a separate profile and a 25-second timeout; fallback to built-in on failure. Legacy DOC/XLS/PPT require LibreOffice. Content indexing is unchanged.

## License / Licence

Project license: GNU AGPL-3.0-only (https://www.gnu.org/licenses/agpl-3.0.html). Third-party components retain their own licenses.
