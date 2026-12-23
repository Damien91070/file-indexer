@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\FileIndexer\FileIndexer.exe" (echo Run Compiler.cmd first & goto fail)
".venv\Scripts\python.exe" verify_build.py || goto fail
if not defined ISCC for %%V in (7 6) do (
    for %%D in ("%LOCALAPPDATA%\Programs" "%ProgramFiles%" "%ProgramFiles(x86)%") do (
        if not defined ISCC if exist "%%~D\Inno Setup %%V\ISCC.exe" set "ISCC=%%~D\Inno Setup %%V\ISCC.exe"
    )
)
if not defined ISCC (echo Inno Setup 6 or 7 not found & goto fail)
echo Compiler: "%ISCC%"
"%ISCC%" --version | findstr /x /l "7.1.1" >nul || goto fail
"%ISCC%" FileIndexer.iss || goto fail
".venv\Scripts\python.exe" package_release.py || goto fail
echo Build complete. See release\
if not defined CI pause
exit /b 0
:fail
echo Build failed. See errors above.
if not defined CI pause
exit /b 1
