@echo off
rem Starts OpenCam Lightgun from source (to try it before building the exe)
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe ( echo Run install.bat first & pause & exit /b 1 )
.venv\Scripts\python -c "import pystray, PIL" 2>nul || .venv\Scripts\python -m pip install --find-links wheels pystray pillow
start "" .venv\Scripts\pythonw.exe src\OpenCamLightgun.py
