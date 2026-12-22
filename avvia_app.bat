@echo off
rem Avvia l'applicazione OpenCam Lightgun dai sorgenti (per provarla prima di creare l'exe)
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe ( echo Esegui prima install.bat & pause & exit /b 1 )
.venv\Scripts\python -c "import pystray, PIL" 2>nul || .venv\Scripts\python -m pip install --find-links wheels pystray pillow
start "" .venv\Scripts\pythonw.exe src\OpenCamLightgun.py
