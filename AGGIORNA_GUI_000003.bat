@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   ANDREA AI STUDIO - AGGIORNAMENTO GUI 000003
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERRORE: ambiente virtuale non trovato.
    echo Esegui prima INSTALLA.bat
    pause
    exit /b 1
)

set QT_QPA_PLATFORM=offscreen
".venv\Scripts\python.exe" -m pytest

if errorlevel 1 (
    echo.
    echo ERRORE: uno o piu test non sono riusciti.
    pause
    exit /b 1
)

set QT_QPA_PLATFORM=
".venv\Scripts\python.exe" -m andrea_ai_studio
