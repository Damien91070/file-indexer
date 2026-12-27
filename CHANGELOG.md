# Changelog

## 2.4.14 — 27/12/2026

Dimensions du tableau mémorisées, suppression réelle avec confirmation, accélération des tris nom et taille, correction du suivi des indexations rapprochées et de la fermeture des fenêtres. Voir VALIDATION.md.

## 2.4.13 — 27/12/2026

- Réglages > Affichage : saisir de 1 à 20 000 résultats par page, 5 000 par défaut.
- Compteur et page lus dans un même instantané SQLite.
- Recherche des chemins sans distinction de casse Unicode.
- Diagnostic local isolé avec FileIndexer.exe --self-test. Code 0 en cas de succès.

## 2.4.12 — 27/12/2026

Pagination, accès direct et nombre de résultats par page dans Réglages > Affichage. Export CSV de la page courante.

## 2.4.11 — 27/12/2026

- Le tri porte sur tous les fichiers filtrés avant la limite des 5 000 lignes affichées et exportées. Taille et Modification commencent en ordre décroissant.
- Taille minimale dans la recherche et les doublons en octets, Ko, Mo, Go ou To (base 1 000). Virgule et point acceptés. La colonne Taille conserve ses unités binaires.
- Le calendrier de la 2.4.10 affiche la période active en bleu. Réinitialiser efface les critères.


## 2.4.9
- Display an update notification at startup when a newer stable release is available.
- Show installed and available versions.
- Add localized French and English update dialogs.
- Explain source-only releases and offer GitHub navigation.
- Keep automatic installer execution disabled.


## 2.4.8
- Remember the last selected or manually entered indexing folder.
- Save the indexing folder when closing the application.
- Preserve saved paths when network shares are unavailable.
- Detect new GitHub releases without precompiled installers.
- Add six automated update regression tests.
- Keep automatic installer execution disabled.

## 2.4.7
- Fix missing module import in preview request and result handlers.
- Validate Windows CI build with pinned Python, VLC and Inno Setup; download and verify Inno Setup directly.
- Finalize bilingual documentation; no functional changes.

## 2.4.6
- Top-aligned image/PDF previews, automatic legacy Office conversion, Word tabs and wider table cells.

## 2.4.5
- Native Office/ODF previews and optional LibreOffice PDF rendering.

## 2.4.4
- Pin Windows build environment and dependencies; keep automatic execution disabled.

## 2.4.3

- Suspend automatic installer execution pending independent release signing.
- Keep update notifications and manual GitHub release navigation.
- Document build dependency inventory and AI assistance.

## 2.4.2
- Duplicate folder pickers, localized dialog buttons, selection-aware actions and integer byte sizes.
- Remember last indexed root; default to user home on fresh installs.
- Publication checklist and bilingual documentation.

## 2.4.1
- Unified compact toolbar with Index / Refresh and Stop actions shared with menus.
- Folder picker, grouped actions and shortcut tooltips; removed redundant heading.
- Folder picker disabled during active scans.

## 2.4.0
- Compact toolbar, menus, context actions and duplicate reports with optional hash cache.

## 2.3.0
- Branded installer artwork and bilingual launch label.
- Windows executable version metadata.
- Inno Setup 6/7 detection and visible build failures.
- Portable archive and SHA-256 for both distributions.
- Clickable GitHub link in About.
- Additional English scan status and size translations; scan error logging.
- Manual CI artifact build and preliminary licensing inventory.

## 2.2.0
- Offline per-user installer, bundled runtime checks, single-instance protection.
