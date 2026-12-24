# Third-party licensing review / Revue des licences

The maintainer reports completing the third-party licensing review. This table is an orientation inventory, not a substitute for the actual notices, module-specific terms or corresponding-source materials. Verify that the final installer and portable distribution include or provide all required materials before publication.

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

AGPL-3.0-only has been selected by the maintainer. The full project license text is stored in LICENSE. See licenses/ for collected notices. PyMuPDF AGPL obligations require particular review; GPL-3.0 alone does not remove them. Review the combined distribution under AGPL-3.0. Retain all notices, provide required corresponding source and build instructions, and review codec-specific terms. Record exact versions and hashes from the actual Windows build. No personal data should be included in release artifacts.

## Corresponding source information

See [THIRD_PARTY_SOURCES.md](THIRD_PARTY_SOURCES.md)
for upstream source archives, exact versions and SHA-256 hashes.

The maintainer retains private archival copies of the six
principal upstream source archives.

Final verification of corresponding source materials,
module-specific licenses and public availability remains
required before binary publication.
