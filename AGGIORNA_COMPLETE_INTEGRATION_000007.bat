@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   ANDREA AI STUDIO - COMPLETE INTEGRATION 000007
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERRORE: ambiente virtuale del progetto non trovato.
    pause
    exit /b 1
)

echo Installazione aggiornamento...
".venv\Scripts\python.exe" "INSTALLA_000007.py"
if errorlevel 1 goto errore

echo.
echo Verifica sintassi...
".venv\Scripts\python.exe" -m py_compile ^
  "src\andrea_ai_studio\core\facefusion_runner.py" ^
  "src\andrea_ai_studio\ui\main_window.py"
if errorlevel 1 goto errore

echo.
echo Esecuzione test...
set QT_QPA_PLATFORM=offscreen
".venv\Scripts\python.exe" -m pytest
if errorlevel 1 goto errore

echo.
echo Test superati. Avvio Andrea AI Studio...
set QT_QPA_PLATFORM=
".venv\Scripts\python.exe" -m andrea_ai_studio
exit /b 0

:errore
echo.
echo AGGIORNAMENTO NON COMPLETATO.
echo Backup disponibile in backups\000007
pause
exit /b 1
