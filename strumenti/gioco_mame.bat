@echo off
rem Avvia MAME (config "mame") con il bordo OpenCam disegnato da MAME + tracking e mouse come pistola
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe ( echo Esegui prima install.bat & pause & exit /b 1 )
.venv\Scripts\python src\main.py --mame %*
if errorlevel 1 pause
