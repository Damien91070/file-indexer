@echo off
cd /d "%~dp0"
py -3.12 bundle_vlc.py %*
if errorlevel 1 (echo Echec de l integration VLC. & pause & exit /b 1)
pause
