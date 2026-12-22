@echo off
rem Writes reshade\OpenCamBorder.ini with the border thickness and colour from the settings
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe ( echo Run install.bat first & pause & exit /b 1 )
.venv\Scripts\python src\tools\make_reshade_preset.py
pause
