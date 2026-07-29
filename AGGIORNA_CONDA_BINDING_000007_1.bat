@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   ANDREA AI STUDIO - CONDA BINDING 000007.1
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERRORE: ambiente virtuale del progetto non trovato.
    pause
    exit /b 1
)

echo Installazione correzione definitiva...
".venv\Scripts\python.exe" "INSTALLA_000007_1.py"
if errorlevel 1 goto errore

echo.
echo Verifica sintassi...
".venv\Scripts\python.exe" -m py_compile ^
  "src\andrea_ai_studio\core\facefusion_connector.py" ^
  "src\andrea_ai_studio\core\facefusion_runner.py" ^
  "src\andrea_ai_studio\ui\main_window.py"
if errorlevel 1 goto errore

echo.
echo Esecuzione test...
set QT_QPA_PLATFORM=offscreen
".venv\Scripts\python.exe" -m pytest
if errorlevel 1 goto errore

echo.
echo Tutti i test sono riusciti.
echo Avvio Andrea AI Studio...
set QT_QPA_PLATFORM=
".venv\Scripts\python.exe" -m andrea_ai_studio
exit /b 0

:errore
echo.
echo CORREZIONE NON COMPLETATA.
echo Backup disponibile in backups\000007_1
pause
exit /b 1
