# Windows build reference

- Windows 11 x64 (local); windows-latest (CI).
- Python 3.12.10 x64, VLC 3.0.23 x64, Inno Setup 7.1.1.
- Python dependencies: requirements-lock.txt (20 pinned packages).

Run Installer.cmd, Compiler.cmd, Build-Setup.cmd. CI installs Python and VLC, downloads Inno Setup from the official GitHub release and checks SHA-256, Authenticode and compiler version before building. The workflow runs automated tests and uploads release artifacts; it does not publish releases.

Validated CI: [run 51469359258](https://github.com/Damien91070/file-indexer/actions/runs/51469359258), commit 564c6bae48d037a6ba90decdb9bd68a4772c95f7. All steps succeeded. The maintainer reports successful installer and portable tests. This demonstrates a clean CI build, not byte-for-byte reproducibility or validation of later commits.

Keep exact tool installers and dependency archives for recovery. Do not silently relax pinned versions or integrity checks. Automatic installer execution remains disabled pending independent signing.
