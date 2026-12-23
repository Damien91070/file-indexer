@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Lance Installer.cmd avant ce script.
 pause
 exit /b 1
)
.venv\Scripts\python.exe indexer.py
pause
