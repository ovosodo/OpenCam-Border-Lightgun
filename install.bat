@echo off
setlocal
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo [ERRORE] Python 3 non trovato. Installa Python 3.10-3.14 da python.org e spunta "Add python.exe to PATH".
  pause
  exit /b 1
)
%PY% --version
if not exist .venv\Scripts\python.exe (
  %PY% -m venv .venv
  if errorlevel 1 ( echo [ERRORE] creazione ambiente virtuale fallita & pause & exit /b 1 )
)
echo Installo i pacchetti dalla cartella wheels...
.venv\Scripts\python -m pip install --no-index --find-links wheels -r requirements.txt
if errorlevel 1 (
  echo Pacchetti locali non adatti a questa versione di Python, provo online...
  .venv\Scripts\python -m pip install -r requirements.txt
  if errorlevel 1 ( echo [ERRORE] installazione fallita & pause & exit /b 1 )
)
.venv\Scripts\python -c "import cv2, numpy; print('OpenCV', cv2.__version__, '- NumPy', numpy.__version__)"
.venv\Scripts\python src\tests\test_synthetic.py
echo.
echo Installazione completata. Avvia con avvia_app.bat
pause
