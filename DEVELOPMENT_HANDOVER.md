# File Indexer — dossier de reprise technique

**Référence : v2.4.7 · 24 décembre 2026**  
Mainteneur : Damien91070 · Développement assisté par OpenAI ChatGPT  
Dépôt : https://github.com/Damien91070/file-indexer

## 1. État de référence

Application Windows x64 de recherche locale de fichiers, conçue notamment pour les partages SMB d'un NAS. Aucun serveur d'indexation ni service IA requis. Le lecteur K: était un cas de test, pas une dépendance du produit. Le NAS de référence utilise OMV 8 / Debian 13 ; l'application s'exécute sur Windows, pas sur le NAS.

- Sources initiales : commit `c86d4d4`.
- CI validée : commit `564c6bae48d037a6ba90decdb9bd68a4772c95f7`, branche main.
- Exécution : https://github.com/Damien91070/file-indexer/actions/runs/51469359258/job/159054324579
- Toutes les étapes CI ont réussi, y compris tests, compilation et empaquetage. Artefact `FileIndexer-release`, ID 17719802596, 256284865 octets, expiration 24 mars 2027. SHA256 de l'artefact externe : `6073a25712a643bb5016c865643a5764267aef71020f45fdd11a6ccad2b25635` (distinct des empreintes des fichiers internes).
- Le mainteneur déclare avoir testé l'installateur CI sur VM Windows 11, le portable et finalisé les licences tierces. Les justificatifs détaillés de conformité ne sont pas inclus dans ce dossier.
- Dépôt encore privé selon le dernier état connu. Publication publique non effectuée à cette date.

Ce document s'appuie sur les sources archivées v2.4.7, l'historique de développement et les résultats CI consultés. Les modifications locales ultérieures de licences ne sont pas auditées ici. En cas de divergence, le code du commit effectivement utilisé prime.

## 2. Architecture et fichiers

| Fichier | Responsabilité |
|---|---|
| `indexer.py` | Point d'entrée, interface PySide6, SQLite, scan, recherche, orchestration des threads, aperçus, VLC, préférences et migration |
| `duplicate_engine.py` | Analyse SHA-256, filtres, comparaison de dossiers, cache facultatif |
| `office_preview.py` | Aperçus Office/ODF natifs et conversion PDF LibreOffice |
| `translations.py` | Dictionnaire français vers anglais, utilisé par `tr()` |
| `updater.py` | Version, consultation des releases GitHub, validation des téléchargements ; exécution interdite |
| `Installer.cmd` | Préparation de l'environnement local |
| `Lancer.cmd`, `Lancer.vbs`, `Lancer-Debug.cmd` | Démarrage local et diagnostic |
| `Compiler.cmd`, `bundle_vlc.py` | Vérification Python/VLC, PyInstaller onedir et intégration des bibliothèques VLC |
| `Build-Setup.cmd`, `verify_build.py` | Contrôles de distribution, compilation Inno Setup |
| `FileIndexer.iss` | Installation Windows par utilisateur, sans élévation requise |
| `package_release.py` | ZIP portable et empreintes SHA256 |
| `version_info.txt`, `file-indexer.ico`, `wizard*.bmp` | Métadonnées Windows et identité visuelle |
| `.github/workflows/build.yml` | Compilation Windows CI manuelle |
| `requirements-lock.txt` | Versions Python exactes de référence |
| `tests/` | Tests automatisés ciblés |
| `README.md`, `README.fr.md`, `SECURITY.md`, `THIRD_PARTY.md`, `BUILD_ENVIRONMENT.md`, `RELEASE_CHECKLIST.md`, `CHANGELOG.md` | Documentation à maintenir |

## 3. Données et indexation

Base par défaut : `%LOCALAPPDATA%\\FileIndexer\\index.sqlite3`. Journaux par défaut dans le même répertoire (`application.log`, `media.log`, rotation 1 Mo, deux archives). Les réglages permettent de modifier les chemins ; vérifier les chemins actifs avant tout diagnostic. QSettings utilise `FileIndexer/FileIndexer`. Une migration des anciennes données DamienFileIndexer existe dans `migrate_settings()`.

`connect()` ouvre SQLite avec timeout 30 s, WAL, table `files` (id, path unique, root, name, ext, size, mtime, content, status, seen), index `root_idx` et table virtuelle FTS5 `search` avec tokenizer unicode61 et suppression des diacritiques. Les triggers ai/ad/au synchronisent l'index texte.

`scan()` parcourt les répertoires via `os.scandir`, ignore liens symboliques et jonctions détectables, compare taille et mtime en nanosecondes, met à jour les entrées et valide tous les 100 fichiers. Les anciennes entrées ne sont purgées qu'après scan complet sans erreur et non interrompu. Ne pas supprimer cette protection : un partage SMB inaccessible ne doit pas vider l'index. `safe_meta()` borne les entiers à la plage SQLite signée 64 bits ; les valeurs atypiques deviennent NULL.

`extract()` indexe le texte de fichiers texte/code, PDF, DOCX et XLSX, pas tous les formats prévisualisables. Limite de fichier 20 Mio, texte brut lu jusqu'à 500000 octets, PDF 100 pages, XLSX 10000 lignes, résultat limité à 200000 caractères. Pas d'OCR. `find()` utilise une recherche de sous-chaîne sur le chemin ou FTS5 avec préfixes et AND, filtres catégorie/extension/taille/date, maximum 5000 résultats affichés (pas une limite d'indexation).

Attention : l'index contient chemins et extraits potentiellement privés. Ne jamais le joindre à un ticket public. Pour sauvegarder SQLite, fermer l'application ou utiliser l'API SQLite backup ; ne pas copier seulement le fichier principal pendant une écriture WAL.

## 4. Doublons

`duplicates()` récupère les entrées indexées de taille positive. `duplicate_engine.analyze()` filtre les chemins, extensions et tailles, ne hache que les tailles répétées, lit par blocs de 1 Mio, vérifie les métadonnées avant/après lecture. Cache optionnel `duplicate_hash` basé sur taille, mtime, ctime, périphérique et inode ; désactivé pour une vérification forte. Une comparaison de deux dossiers exige un résultat dans chacun. Rafraîchir l'index avant analyse. Les fichiers vides sont exclus. Les résultats peuvent être exportés en CSV. Aucune suppression automatique des fichiers sources.

## 5. Aperçus et interface

Interface Qt FR/EN, barre d'outils et menus compacts, panneau permanent redimensionnable, aperçu au clic ou survol optionnel, double-clic pour ouverture externe. Les opérations longues utilisent des threads et des files de messages ; conserver les mises à jour des widgets sur le thread GUI. `request_preview()`, `launch_preview()`, `preview_job()`, `preview_poll()` gèrent les requêtes et résultats ; éviter d'afficher un résultat obsolète après changement de sélection.

- PDF : PyMuPDF, page rendue en QImage copiée, maximum 100 Mio, résolution plafonnée autour de 1600 px.
- Images : QImageReader, rotation automatique, maximum 50 Mio.
- Texte et Office : limite 20 Mio.
- Office natif : DOCX/XLSX/PPTX/ODT/ODS/ODP, HTML avec texte, images et tableaux selon format ; ce n'est pas une reproduction fidèle de la mise en page.
- LibreOffice optionnel : `libreoffice()` cherche soffice.com dans Program Files puis PATH. `render_pdf()` copie le document en temporaire local, utilise un profil isolé, mode headless, sécurité macros niveau 3, réglage de liens Writer à 0, timeout 25 s. Ces protections ne constituent pas un sandbox. Les anciens DOC/XLS/PPT nécessitent LibreOffice ; repli natif lorsque possible. LibreOffice n'est pas inclus dans la distribution.
- Audio/vidéo : python-vlc et LibVLC embarqué, contrôles lecture/pause/stop, volume, mute, seek, plein écran, réglages de décodage. Examiner `media.log` en cas d'échec et essayer le décodage CPU. Ne pas dépendre d'une installation VLC externe pour l'exécutable distribué.

## 6. Historique et régressions à éviter

| Version | Évolution / incident |
|---|---|
| 1.0 | Index SMB local ; dépassement INTEGER SQLite après environ 52500 fichiers ; corrigé par contrôle des métadonnées |
| 1.1 | Doublons SHA256, filtres, statistiques, actualisation |
| 1.2–1.4 | Aperçus documents/images/texte, panneau permanent, survol optionnel et traitement asynchrone |
| 1.5.x | VLC intégré, lecture audio/vidéo, réglages et diagnostic matériel |
| 1.6.x | Réglages, chemins DB/journaux, migration et options de lecture |
| 2.0 | Renommage File Indexer, FR/EN, consultation des mises à jour GitHub |
| 2.1.1 | Correction du plantage À propos |
| 2.2.0 | Installateur autonome, protection instance unique, validation VM Windows 11 |
| 2.3.0 | Portable, SHA256, métadonnées EXE, documentation et CI |
| 2.4.0–2.4.2 | Menus/barre d'outils, doublons avancés, sélecteurs, Annuler FR, tailles entières, chemin initial non imposé |
| 2.4.3 | Exécution automatique des mises à jour désactivée en attente d'authentification indépendante |
| 2.4.4 | Environnement Windows et 20 dépendances verrouillés |
| 2.4.5 | Deux moteurs Office, formats ODF et conversion LibreOffice |
| 2.4.6 | Alignement haut PDF, onglets Word, tableaux élargis, anciens formats automatiques ; régression NameError |
| 2.4.7 | Import global `office_preview` rétabli ; test AST de non-régression |
| CI 564c6ba | Chocolatey ne proposait pas Inno Setup 7.1.1 ; installation directe officielle avec contrôles SHA256, Authenticode et version ; CI réussie |

## 7. Compilation reproductible (Windows x64)

Référence : Python 3.12.10, VLC 3.0.23 x64, Inno Setup 7.1.1. Les 20 versions exactes sont celles de `requirements-lock.txt`. Ne pas remplacer le verrou par des versions flottantes sans test.

Depuis le dossier source local, PowerShell non administrateur :

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe .\indexer.py
# Fermer l'application avant compilation
.\Compiler.cmd
.\Build-Setup.cmd
```

Installer au préalable les versions exactes de Python, VLC et Inno Setup ; `Installer.cmd` constitue également une procédure locale de préparation à inspecter. `Compiler.cmd` vérifie Python et libvlc.dll, utilise PyInstaller `--onedir --windowed`, inclut PyMuPDF et VLC, copie les plugins sans `plugins.dat`. Le dossier `dist/FileIndexer` entier est indispensable, y compris `_internal` et `vlc`. `Build-Setup.cmd` recherche ISCC ou utilise la variable ISCC, vérifie 7.1.1, lance Inno Setup puis `package_release.py`.

Sorties attendues dans `release/` : `FileIndexer-Setup-v2.4.7-x64.exe`, `FileIndexer-Portable-v2.4.7-x64.zip`, un fichier `.sha256` pour chacun. Installation par utilisateur sous `%LOCALAPPDATA%\\Programs\\FileIndexer`.

CI : Actions > Windows build > Run workflow > main. Ne pas relancer un ancien job pour tester un nouveau commit. Le workflow corrigé télécharge Inno Setup 7.1.1 directement depuis jrsoftware/issrc, vérifie SHA256 et signature Authenticode, contrôle ISCC et exporte son chemin via GITHUB_ENV. Ne pas désactiver les vérifications si un téléchargement échoue ; vérifier la provenance et le fichier de référence. Télécharger les artefacts avant expiration. La réussite CI prouve une reconstruction fonctionnelle du paquet, pas une identité binaire bit à bit ni l'absence de vulnérabilités.

## 8. Diagnostic rapide

| Symptôme | Action |
|---|---|
| Lecteur réseau absent | Lancer sans élévation, vérifier `Get-PSDrive`, `Test-Path K:\\` et les droits SMB dans la même session |
| Index incomplet | Vérifier les erreurs et anomalies, accès SMB, `application.log`, état du scan ; ne pas effacer la base par réflexe |
| Recherche limitée à 5000 | Limite d'affichage normale ; affiner les filtres |
| SQLite INTEGER overflow | Vérifier `safe_meta()` et les conversions d'entiers 64 bits |
| Aperçu Office NameError | Vérifier `import office_preview` au niveau module et exécuter le test AST |
| Ancien document sans aperçu | Vérifier installation LibreOffice, chemin soffice, taille, timeout et journaux |
| Vidéo noire / lecture impossible | Examiner `media.log`, tester CPU, vérifier DLL x64 et plugins VLC embarqués |
| Exécutable seul ne démarre pas | Restaurer le dossier onedir complet, ne pas isoler le .exe |
| CI Inno Setup introuvable | Vérifier le commit et le workflow direct, pas l'ancien Chocolatey |
| Build échoue | Vérifier `$LASTEXITCODE`, versions, `verify_build.py`, espace libre et logs ; ne pas publier les anciennes sorties par erreur |

## 9. Tests de non-régression

Tests automatisés existants : `test_duplicates.py`, `test_preview_import.py`, `test_updater.py`. Ils couvrent une partie seulement des fonctionnalités. À chaque changement, exécuter la suite et les tests manuels pertinents :

- Indexer un dossier temporaire puis un partage SMB, interrompre un scan, simuler une indisponibilité, modifier/renommer/supprimer un fichier de test ; vérifier conservation et actualisation des entrées.
- Tester accents, filtres, recherche de contenu, tri numérique et export CSV.
- Créer deux fichiers identiques et un différent de même taille ; vérifier doublons avec/sans cache et comparaison de dossiers ; aucune suppression.
- Vérifier PDF multipage, images, texte, DOCX avec photos, XLSX, PPTX, ODT, ODS, ODP ; tester les deux moteurs, DOC/XLS/PPT avec LibreOffice, absence de LibreOffice, sélection rapide et survol.
- Tester audio/vidéo, volume, pause, seek, plein écran, décodage CPU.
- Vérifier FR/EN, À propos, chemins personnalisés, migration, fermeture et relance.
- Tester installation, portable et désinstallation sur VM propre sans Python/VLC ; tester LibreOffice séparément. Vérifier les données utilisateur après mise à niveau et désinstallation.
- Vérifier que les mises à jour restent manuelles et que les checksums correspondent.

Historique de validation : environ 54602 fichiers indexés lors des tests antérieurs ; un test doublons a donné un groupe de deux fichiers totalisant 26 octets, sans erreur. Les tests Office et la correction v2.4.7 ont été confirmés par le mainteneur. Ces observations ne remplacent pas une nouvelle campagne après modification.

## 10. Sécurité, licences et publication

Licence projet choisie : AGPL-3.0-only. Maintenir les notices et l'attribution d'assistance IA. PyMuPDF, Qt/PySide6, VLC et ses plugins, CPython et autres dépendances ont leurs propres conditions. La conformité a été déclarée terminée par le mainteneur ; conserver les notices, inventaires, sources correspondantes ou modalités conformes d'accès et preuves de revue pour chaque binaire distribué. Vérifier notamment que les notices sont effectivement livrées dans le setup et le portable, pas seulement présentes dans Git. Ce document n'est pas une validation juridique indépendante.

`updater.launch()` doit continuer à refuser l'exécution automatique. HTTPS et checksum publié avec le binaire ne constituent pas une authentification indépendante. Ne réactiver qu'après conception et tests de signature, gestion des clés et mises à niveau Windows. Ne jamais stocker de clé privée, token, base personnelle ou logs dans Git.

Pour une nouvelle version, synchroniser au minimum `updater.VERSION`, `FileIndexer.iss` (version, nom du setup et métadonnées), `version_info.txt`, documentation et changelog ; rechercher toutes les occurrences de l'ancienne version. Compiler depuis un arbre propre, vérifier les artefacts et leurs empreintes, tester sur VM, créer le tag et la release seulement après validation. Ne pas confondre artefact CI temporaire et release publique durable.

## 11. Archivage et reprise après perte

Conserver le projet complet sur le NAS sous `04 - Projets/Developpement/FileIndexer` (nom proposé), avec `.git`, sources, licences, dépendances, VLC, outils de compilation, releases et archives antérieures. Le dépôt Git ignore volontairement `.venv`, VLC de travail, builds, bases et logs. Vérifier que le dossier de notices VLC n'est pas exclu par un motif Git trop large (`/vlc/` plutôt que `vlc/`). Une archive de `.venv` n'est pas portable entre chemins : conserver les installateurs et, idéalement, un wheelhouse vérifié.

Après validation finale : fermer les processus, créer un ZIP intégral avec 7-Zip, inclure les fichiers cachés, tester l'archive, générer SHA256, copier sur NAS et comparer l'empreinte. Ne pas écraser une archive existante ni supprimer les sources. Vérifier inclusion dans le backup quotidien de 23 h. Le script automatisé reste à créer lorsque la version finale sera figée. Garder l'archive privée si elle contient des fichiers non suivis ou données personnelles.

Reprise depuis GitHub : `git clone https://github.com/Damien91070/file-indexer.git` (authentification nécessaire tant que privé), puis sélectionner le tag/commit souhaité et reconstruire selon section 7. Vérifier la disponibilité des outils externes.

## 12. Consignes pour une future session de développement

Transmettre ce document, le ZIP des sources ou l'accès au dépôt, le commit actuel, le résultat de `git status`, le symptôme exact, les étapes de reproduction et les logs expurgés. Demander une correction ciblée, sans régression de l'interface ni changement de dépendances non justifié. Lire les fichiers actuels avant de modifier. Préserver la base existante et les protections de scan, la lecture SMB non administrateur, les deux moteurs Office et la désactivation de l'auto-installation. Fournir les fichiers modifiés, les tests réellement exécutés et les limites des vérifications. Ne pas déclarer un build Windows réussi sans preuve.

## 13. Étapes restantes à la date de rédaction

- [x] Développement v2.4.7, tests locaux, dépôt privé, CI réussie.
- [x] Installateur CI, portable CI, licences : validations déclarées par le mainteneur.
- [ ] Intégrer et relire ce document de reprise.
- [ ] Finaliser README FR/EN et documentation, notamment BUILD_ENVIRONMENT.md dont les anciennes réserves CI sont désormais dépassées.
- [ ] Valider la version publique définitive.
- [ ] Créer le script PowerShell d'archivage complet et sauvegarder sur NAS.
- [ ] Rendre le dépôt public et publier la première release officielle.

## Addendum - v2.4.8

- Last indexing folder persisted through QSettings.
- Source-only release detection supported.
- Automatic installer execution remains disabled.
- Maintainer reports 10 automated tests passed and successful manual folder persistence tests.
- Public binary redistribution review remains pending.


## Version 2.4.9

- Automatic update notification at startup.
- Localized update dialog with version information.
- Source-only release support retained.
- Source-only public distribution policy retained.
- Automatic installer execution remains disabled.
- Maintainer validated the simulated v2.4.10 notification.

## Backup infrastructure and recovery - 2026-12-24

### Current project status

- Current application version: 2.4.9.
- Maintainer: Damien91070.
- Repository: https://github.com/Damien91070/file-indexer
- License: AGPL-3.0-only.
- Development assisted by OpenAI ChatGPT.
- Windows compilation and installation validated by maintainer.
- Automatic update notification validated with simulated v2.4.10.
- Public releases must remain source-only until redistribution compliance is resolved.

### Development environment

- Project directory: G:\a trier\FileIndexer
- Python: 3.12.10 x64.
- Virtual environment: .venv
- VLC: 3.0.23 x64.
- Inno Setup: 7.1.1.
- 7-Zip: 26.03 x64.
- Operating system: Windows 11 Pro.
- NAS: Ugreen DXP6800 Pro, Debian 13, OMV 8, RAID 10.
- NAS mapped drive: K:\
- Run application and backup scripts without elevation to preserve mapped drive access.

### NAS backup layout

Root directory:
K:\04 - Projets\Développement\FileIndexer

Subdirectories:
- Archives: complete development ZIP archives and SHA256 files.
- Sources tierces: original third-party source archives and inventory.

Backup scripts:
- Archive-FileIndexer.ps1
- Create Backup Archive File Indexer.bat
- Create Full Backup File Indexer.bat
- Create Complete Backup File Indexer.bat

### Backup script responsibilities

Archive-FileIndexer.ps1:
- Detects application version from updater.py.
- Checks Git working tree and origin/main synchronization.
- Checks installer and portable package SHA256.
- Archives the entire development directory, including .git,
  .venv, VLC, build files, releases and documentation.
- Tests the ZIP archive with 7-Zip.
- Copies the archive to the NAS using a temporary partial file.
- Verifies the copied archive SHA256.
- Retains the local temporary archive.
- Does not automatically delete previous backups.

Create Backup Archive File Indexer.bat:
- Calls Archive-FileIndexer.ps1.
- Uses the Archives subdirectory beside the BAT.

Create Full Backup File Indexer.bat:
- Detects version from the local development project.
- Compresses the entire NAS FileIndexer directory.
- Uses 7-Zip LZMA2, compression level 5, multithreading.
- Creates the archive outside the source directory.
- Tests archive integrity and generates SHA256.

Create Complete Backup File Indexer.bat:
- Runs development backup first.
- Runs global NAS backup second.
- Stops on a reported failure.
- Requires interactive OUI confirmations.
- Does not delete existing archives.

### Standard release and backup workflow

1. Update application code and version metadata.
2. Run automated tests.
3. Run Compiler.cmd.
4. Run Build-Setup.cmd.
5. Verify installer and portable SHA256.
6. Install and validate the application.
7. Commit and push source code to GitHub main.
8. Publish source-only GitHub release.
9. Run Create Complete Backup File Indexer.bat.
10. Verify the resulting archive and SHA256.
11. Confirm independent backup to the Windows backup server.

### Last verified global archive

FileIndexer-v2.4.9-FULL-20261224-025448.7z

Location:
K:\04 - Projets\Développement

Size: 4.81 GiB.

SHA256:
CDE44E4970FBF739D704B4EA50A0E703C3FE384274E16047AF16878B98403E13

Archive integrity test: passed.
Full development restoration test: pending.

### Recovery procedure

1. Verify the FULL archive SHA256 against its sidecar.
2. Test the FULL archive using 7-Zip.
3. Extract the FULL archive to a temporary directory.
4. Locate the latest development ZIP inside Archives.
5. Verify the development ZIP SHA256 and integrity.
6. Extract the development ZIP.
7. Restore the project to G:\a trier\FileIndexer.
8. Restore the NAS backup directory and scripts.
9. Verify Git status, history and remote configuration.
10. Verify Python, VLC and Inno Setup versions.
11. Recreate .venv if the restored environment is unusable.
12. Install dependencies from requirements-lock.txt if required.
13. Run automated tests and rebuild the application.
14. Validate installer, portable package and application.

Python virtual environments are not guaranteed to be portable.
Original development tool installers are not guaranteed to be included.

Application SQLite data and Windows preferences are separate
from development backups and require independent protection.

### Remaining development tasks

- Integrated update download with progress.
- Download and install workflow.
- Independent installer signature verification.
- Secure automatic installation.
- Application shutdown and restart during updates.
- Third-party binary redistribution compliance.
- Real-world update detection after public release.
- Full backup restoration test.

Automatic installer execution must remain disabled until
installer authenticity can be independently verified.

### Backup policy

The NAS is backed up daily at 23:00 to a separate 10 TB HDD
on the Windows 11 backup server.

Confirm that the FULL archives and SHA256 files are included.

Do not delete the original development and NAS directories
until restoration and independent backup have been validated.

### Future ChatGPT handover

Provide DEVELOPMENT_HANDOVER.md and the GitHub repository URL.
Provide the actual BAT and PowerShell scripts when modifying backups.
Consult CHANGELOG.md, BUILD_ENVIRONMENT.md, requirements-lock.txt,
THIRD_PARTY.md, THIRD_PARTY_SOURCES.md and RELEASE_CHECKLIST.md.

Do not assume previous ChatGPT conversations are available.
Inspect current source files before applying new modifications.

