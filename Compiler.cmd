@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe goto fail
.venv\Scripts\python.exe -c "import sys; assert sys.version_info[:3] == (3,12,10), sys.version" || goto fail
.venv\Scripts\python.exe bundle_vlc.py || goto fail
powershell -NoProfile -Command "if ((Get-Item 'vlc/libvlc.dll').VersionInfo.FileVersion -ne '3.0.23') { exit 1 }" || goto fail
.venv\Scripts\python.exe -m PyInstaller --noconfirm --onedir --windowed --name FileIndexer --version-file version_info.txt --icon file-indexer.ico --add-data "file-indexer.ico;." --collect-all pymupdf --hidden-import vlc indexer.py || goto fail
robocopy vlc dist\FileIndexer\vlc /E /R:1 /W:1 /XF plugins.dat
if errorlevel 8 goto fail
if exist "dist\FileIndexer\vlc\plugins\plugins.dat" del /f /q "dist\FileIndexer\vlc\plugins\plugins.dat"
if exist "dist\FileIndexer\vlc\plugins\plugins.dat" goto fail
copy /Y LICENSE "dist\FileIndexer\LICENSE" || goto fail
copy /Y THIRD_PARTY.md "dist\FileIndexer\THIRD_PARTY.md" || goto fail
copy /Y THIRD_PARTY_SOURCES.md "dist\FileIndexer\THIRD_PARTY_SOURCES.md" || goto fail
copy /Y README.txt "dist\FileIndexer\README.txt" || goto fail
robocopy licenses dist\FileIndexer\licenses /E /R:1 /W:1
if errorlevel 8 goto fail
echo Compilation et integration VLC terminees.
if not defined CI pause
exit /b 0
:fail
echo Echec. Verifie Installer.cmd et VLC x64.
if not defined CI pause
exit /b 1
