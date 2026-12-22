@echo off
rem Modalita gioco con il bordo disegnato da ReShade dentro il gioco: nessun bordo a finestra
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe ( echo Esegui prima install.bat & pause & exit /b 1 )
.venv\Scripts\python src\main.py --gioco --reshade %*
if errorlevel 1 pause
