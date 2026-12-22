@echo off
rem Starts MAME with the OpenCam border drawn by MAME, plus tracking and the mouse as a light gun
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe ( echo Run install.bat first & pause & exit /b 1 )
.venv\Scripts\python src\main.py --mame %*
if errorlevel 1 pause
