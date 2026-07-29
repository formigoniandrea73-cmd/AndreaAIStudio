@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   ANDREA AI STUDIO - FACEFUSION RANKING 000008.1
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERRORE: ambiente virtuale del progetto non trovato.
    echo Esegui questo file da C:\Progetti\AndreaAIStudio
    pause
    exit /b 1
)

echo Applicazione correzione ranking...
".venv\Scripts\python.exe" "INSTALLA_000008_1.py"
if errorlevel 1 goto errore

echo.
echo Verifica sintassi...
".venv\Scripts\python.exe" -m py_compile ^
  "src\andrea_ai_studio\core\facefusion_connector.py"
if errorlevel 1 goto errore

echo.
echo Esecuzione test completi...
set QT_QPA_PLATFORM=offscreen
".venv\Scripts\python.exe" -m pytest
if errorlevel 1 goto errore

echo.
echo ============================================================
echo   TUTTI I TEST SUPERATI
echo ============================================================
echo.
echo Avvio Andrea AI Studio...
set QT_QPA_PLATFORM=
".venv\Scripts\python.exe" -m andrea_ai_studio
exit /b 0

:errore
echo.
echo AGGIORNAMENTO NON COMPLETATO.
echo Backup disponibile in backups\000008_1
pause
exit /b 1
