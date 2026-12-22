@echo off
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe ( echo Esegui prima install.bat & pause & exit /b 1 )
.venv\Scripts\python src\tools\make_reshade_preset.py
pause
