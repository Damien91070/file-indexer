@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe goto fail
start "" ".venv\Scripts\pythonw.exe" "indexer.py"
exit /b 0
:fail
echo Lance Installer.cmd avant ce script.
pause
exit /b 1
