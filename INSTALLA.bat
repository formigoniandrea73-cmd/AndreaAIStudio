@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   ANDREA AI STUDIO - INSTALLAZIONE
echo ============================================================
echo.

if exist ".venv" (
    echo Rimozione del vecchio ambiente virtuale...
    rmdir /s /q ".venv"
)

echo Creazione ambiente Python 3.11...
py -3.11 -m venv .venv

if errorlevel 1 (
    echo.
    echo ERRORE: impossibile creare l'ambiente virtuale.
    pause
    exit /b 1
)

echo.
echo Aggiornamento pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip

if errorlevel 1 (
    echo.
    echo ERRORE durante l'aggiornamento di pip.
    pause
    exit /b 1
)

echo.
echo Installazione dipendenze...
".venv\Scripts\python.exe" -m pip install -e ".[dev]"

if errorlevel 1 (
    echo.
    echo ERRORE durante l'installazione delle dipendenze.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   INSTALLAZIONE COMPLETATA
echo ============================================================
echo.
echo Ora puoi avviare AVVIA.bat
pause