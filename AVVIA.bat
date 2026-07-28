@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe echo Esegui prima INSTALLA.bat & pause & exit /b 1
.venv\Scripts\python.exe -m andrea_ai_studio
if errorlevel 1 pause
