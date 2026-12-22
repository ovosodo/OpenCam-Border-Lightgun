@echo off
rem Game mode: border drawn over the screen, the webcam moves the mouse
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe ( echo Run install.bat first & pause & exit /b 1 )
.venv\Scripts\python src\main.py --gioco %*
if errorlevel 1 pause
