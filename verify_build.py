"""Fail packaging if essential runtime and license files are absent."""
from pathlib import Path
import hashlib
import sys
from bundle_vlc import valid

project = Path(__file__).resolve().parent
root = project / 'dist' / 'FileIndexer'

required = [
    'FileIndexer.exe',
    'python312.dll',
    'Qt6Core.dll',
    'Qt6Gui.dll',
    'Qt6Widgets.dll',
    'qwindows.dll',
    'vcruntime140.dll',
    'vcruntime140_1.dll',
    'msvcp140.dll',
]

missing = [n for n in required if not any(root.rglob(n))]

if not valid(root / 'vlc'):
    missing.append('LibVLC x64/plugins')

if missing:
    sys.exit('Missing bundled runtime: ' + ', '.join(missing))

license_files = [
    project / 'LICENSE',
    project / 'THIRD_PARTY_SOURCES.md', project / 'THIRD_PARTY.md',
    project / 'README.txt',
]

license_dir = project / 'licenses'

if not license_dir.is_dir():
    sys.exit('Missing source licenses directory')

notices = [p for p in license_dir.rglob('*') if p.is_file()]

if not notices:
    sys.exit('Empty source licenses directory')

license_files.extend(notices)

for source in license_files:
    relative = source.relative_to(project)
    target = root / relative

    if not source.is_file():
        sys.exit(f'Missing source file: {relative}')

    if not target.is_file():
        sys.exit(f'Missing bundled file: {relative}')

    if hashlib.sha256(source.read_bytes()).digest() != hashlib.sha256(target.read_bytes()).digest():
        sys.exit(f'Bundled file mismatch: {relative}')

print('Offline runtime files present (not a runtime smoke test).')
print(f'Verified {len(license_files)} documentation and license files.')
