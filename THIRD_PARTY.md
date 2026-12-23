# Third-party licensing review / Revue des licences

This is a preliminary inventory, not a complete redistribution notice. Do not publish binaries until exact installed versions, transitive dependencies, license texts and corresponding-source obligations have been reviewed.

| Component | Typical licensing to verify |
|---|---|
| Python | PSF license |
| PySide6 / Qt | LGPL-3.0 / GPL / commercial; module-specific terms |
| PyMuPDF / MuPDF | AGPL-3.0 or commercial |
| LibVLC and plugins | LGPL/GPL and plugin-specific terms |
| python-vlc | LGPL |
| python-docx | MIT |
| openpyxl | MIT |
| PyInstaller | GPL with bootloader exception |
| Microsoft VC++ runtime | Microsoft redistribution terms |
| Inno Setup | Build tool; check applicable terms |

AGPL-3.0-only has been selected by the maintainer. The full license text must be included before publication. PyMuPDF AGPL obligations require particular review; GPL-3.0 alone does not remove them. Review the combined distribution under AGPL-3.0. Retain all notices, provide required corresponding source and build instructions, and review codec-specific terms. Record exact versions and hashes from the actual Windows build. No personal data should be included in release artifacts.
