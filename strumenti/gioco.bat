@echo off
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe ( echo Esegui prima install.bat & pause & exit /b 1 )
.venv\Scripts\python src\main.py --gioco %*
if errorlevel 1 pause
