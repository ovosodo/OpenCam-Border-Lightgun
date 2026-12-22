@echo off
rem Game mode with the border drawn by ReShade inside the game: no border window
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe ( echo Run install.bat first & pause & exit /b 1 )
.venv\Scripts\python src\main.py --gioco --reshade %*
if errorlevel 1 pause
