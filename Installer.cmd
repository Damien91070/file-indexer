@echo off
cd /d "%~dp0"
py -3.12 -m venv .venv || goto fail
.venv\Scripts\python.exe -c "import sys; assert sys.version_info[:3] == (3,12,10), sys.version" || goto fail
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt || goto fail
.venv\Scripts\python.exe bundle_vlc.py || goto fail
echo Installation terminee. Lance Lancer.vbs.
pause
exit /b 0
:fail
echo Echec. Verifie Python 3.12 et Internet.
pause
exit /b 1
