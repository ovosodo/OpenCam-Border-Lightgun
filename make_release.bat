@echo off
rem Prepares in release\ the clean folder and zip to share. Does not touch Dist\ and publishes nothing.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe ( echo Run install.bat first & pause & exit /b 1 )
.venv\Scripts\python -X utf8 src\tools\make_release.py
pause
