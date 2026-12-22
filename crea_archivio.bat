@echo off
rem Prepara in Rilascio\ la cartella pulita e lo zip da condividere. Non tocca Dist\ e non pubblica niente.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe ( echo Esegui prima install.bat & pause & exit /b 1 )
.venv\Scripts\python -X utf8 src\tools\crea_archivio.py
pause
