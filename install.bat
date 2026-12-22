@echo off
setlocal
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo [ERROR] Python 3 not found. Install Python 3.10-3.14 from python.org and tick "Add python.exe to PATH".
  pause
  exit /b 1
)
%PY% --version
if not exist .venv\Scripts\python.exe (
  %PY% -m venv .venv
  if errorlevel 1 ( echo [ERROR] could not create the virtual environment & pause & exit /b 1 )
)
echo Installing packages from the wheels folder...
.venv\Scripts\python -m pip install --no-index --find-links wheels -r requirements.txt
if errorlevel 1 (
  echo No local packages for this Python version, trying online...
  .venv\Scripts\python -m pip install -r requirements.txt
  if errorlevel 1 ( echo [ERROR] installation failed & pause & exit /b 1 )
)
.venv\Scripts\python -c "import cv2, numpy; print('OpenCV', cv2.__version__, '- NumPy', numpy.__version__)"
.venv\Scripts\python src\tests\test_synthetic.py
echo.
echo Installation complete. Start with start_app.bat
pause
