"""Fail packaging if essential offline runtime files are absent."""
from pathlib import Path
import sys
from bundle_vlc import valid
root=Path(__file__).resolve().parent/'dist'/'FileIndexer'
required=['FileIndexer.exe','python312.dll','Qt6Core.dll','Qt6Gui.dll','Qt6Widgets.dll','qwindows.dll','vcruntime140.dll','vcruntime140_1.dll','msvcp140.dll']
missing=[n for n in required if not any(root.rglob(n))]
if not valid(root/'vlc'): missing.append('LibVLC x64/plugins')
if missing: sys.exit('Missing bundled runtime: '+', '.join(missing))
print('Offline runtime files present (not a runtime smoke test).')
