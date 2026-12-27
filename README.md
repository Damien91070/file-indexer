# File Indexer 2.4.14

[Français](README.fr.md)

File Indexer is a Windows x64 application for searching local folders, NAS shares and accessible network drives. Indexing runs locally using SQLite FTS5, without cloud indexing or subscriptions.

## What's new in v2.4.14

- Sort all matching files before pagination. Choose 1 to 20,000 rows per page under **Settings → Display**.
- Filter by date range using the calendar and set a minimum size in bytes, KB, MB, GB or TB.
- Drag header borders to resize columns and rows.

**Permanent deletion** — Select files on the current page with Ctrl or Shift, press Delete and review the paths before typing `DELETE`. This removes the files from disk or NAS and bypasses the Windows Recycle Bin. Recovery on a network share depends on server settings.

This is a source-only release. See the build instructions and [test results in French](VALIDATION.md).

## Features
- Search by filename or optionally indexed document content.
- SHA-256 duplicate detection with filters and optional metadata-based hash cache; no automatic deletion.
- Preview PDF, images, text, Office and OpenDocument files.
- Embedded LibVLC audio and video playback.
- Optional LibreOffice PDF rendering for improved Office fidelity; legacy DOC/XLS/PPT require LibreOffice.
- French and English interface, configurable storage and video decoding.

## Installation and use
Build the application locally using the instructions below.

Choose an accessible folder, select Index / Refresh, then search. Content indexing is opt-in. Keep the SQLite database on a local disk. For duplicate detection, disable the optional hash cache to reread files. Built-in Office previews are simplified; spreadsheets display up to 200 rows and 30 columns per sheet. LibreOffice conversion uses a temporary local copy, separate profile and 25-second timeout, with built-in fallback where supported.

Uninstall preserves user data. Optional GitHub update checks require internet access; automatic installer execution is disabled. New releases trigger a notification with manual GitHub navigation.

## Build
Windows x64, Python 3.12.10, VLC 3.0.23 and Inno Setup 7.1.1. Run Installer.cmd, Compiler.cmd and Build-Setup.cmd. Outputs and SHA-256 checksums are in release/. See [build environment](BUILD_ENVIRONMENT.md).

## Project status
Version 2.4.7 has passed the Windows CI build; the maintainer reports successful installer and portable tests. Public distribution is subject to the remaining [release checks](RELEASE_CHECKLIST.md).

## License and development
GNU AGPL-3.0-only; see [LICENSE](LICENSE). Third-party components retain their own licenses; see [THIRD_PARTY.md](THIRD_PARTY.md). Developed and maintained by Damien91070 with assistance from OpenAI ChatGPT. Changes are subject to maintainer review and testing.

[Security](SECURITY.md) · [Changelog](CHANGELOG.md)

## Third-party source information

See [THIRD_PARTY_SOURCES.md](THIRD_PARTY_SOURCES.md)
for upstream source references and redistribution information.
