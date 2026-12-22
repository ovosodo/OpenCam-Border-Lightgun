@echo off
rem Test tool: full-screen target with the border, the grid and the aim point, plus diagnostics
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe ( echo Run install.bat first & pause & exit /b 1 )
.venv\Scripts\python src\main.py %*
if errorlevel 1 pause
