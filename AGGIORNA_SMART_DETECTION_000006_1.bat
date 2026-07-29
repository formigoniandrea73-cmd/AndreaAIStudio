@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   ANDREA AI STUDIO - SMART DETECTION 000006.1
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERRORE: ambiente virtuale non trovato.
    pause
    exit /b 1
)

echo Completamento aggiornamento...
".venv\Scripts\python.exe" "APPLICA_000006_1.py"

if errorlevel 1 (
    echo.
    echo CORREZIONE NON APPLICATA.
    pause
    exit /b 1
)

echo.
echo Verifica sintassi...
".venv\Scripts\python.exe" -m py_compile ^
  "src\andrea_ai_studio\core\facefusion_connector.py" ^
  "src\andrea_ai_studio\ui\main_window.py"

if errorlevel 1 (
    echo.
    echo ERRORE DI SINTASSI.
    pause
    exit /b 1
)

echo.
echo Esecuzione test...
set QT_QPA_PLATFORM=offscreen
".venv\Scripts\python.exe" -m pytest

if errorlevel 1 (
    echo.
    echo ERRORE: uno o piu test non sono riusciti.
    pause
    exit /b 1
)

echo.
echo Tutti i test sono riusciti.
echo Avvio applicazione...
set QT_QPA_PLATFORM=
".venv\Scripts\python.exe" -m andrea_ai_studio
