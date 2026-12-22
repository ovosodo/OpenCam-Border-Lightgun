@echo off
rem Crea la cartella Dist\OpenCamLightgun con OpenCamLightgun.exe e tutto quello che serve
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe ( echo Esegui prima install.bat & pause & exit /b 1 )
echo Installo i pacchetti per l'applicazione e PyInstaller...
.venv\Scripts\python -m pip install --find-links wheels -r requirements-app.txt
if errorlevel 1 ( echo [ERRORE] installazione pacchetti & pause & exit /b 1 )
.venv\Scripts\python -m PyInstaller --noconfirm --windowed --name OpenCamLightgun --icon "%~dp0assets\opencam.ico" --distpath build\out --workpath build --specpath build --paths "%~dp0src" "%~dp0src\OpenCamLightgun.py"
if errorlevel 1 ( echo [ERRORE] creazione exe & pause & exit /b 1 )
rem Aggiorna solo il programma: log, impostazioni, elenco giochi e anteprime gia' presenti in Dist restano
tasklist /FI "IMAGENAME eq OpenCamLightgun.exe" | find /I "OpenCamLightgun.exe" >nul && ( echo [ERRORE] OpenCam Lightgun e' aperto: chiudilo dalla tray con Esci e riprova & pause & exit /b 1 )
robocopy build\out\OpenCamLightgun\_internal Dist\OpenCamLightgun\_internal /MIR /NFL /NDL /NJH /NJS >nul
if errorlevel 8 ( echo [ERRORE] copia delle librerie in Dist & pause & exit /b 1 )
copy /Y build\out\OpenCamLightgun\OpenCamLightgun.exe Dist\OpenCamLightgun\ >nul
if errorlevel 1 ( echo [ERRORE] copia dell'exe in Dist & pause & exit /b 1 )
if not exist Dist\OpenCamLightgun\config mkdir Dist\OpenCamLightgun\config
copy /Y config\default.json Dist\OpenCamLightgun\config\ >nul
if not exist Dist\OpenCamLightgun\config\local.json if exist config\local.json copy /Y config\local.json Dist\OpenCamLightgun\config\ >nul
xcopy /E /I /Y reshade Dist\OpenCamLightgun\reshade >nul
if exist copertine xcopy /E /I /Y /D copertine Dist\OpenCamLightgun\copertine >nul
if not exist Dist\OpenCamLightgun\logs mkdir Dist\OpenCamLightgun\logs
copy /Y docs\APP.md Dist\OpenCamLightgun\LEGGIMI.md >nul
copy /Y docs\THIRD_PARTY_NOTICES.md Dist\OpenCamLightgun\ >nul
echo.
echo Fatto: Dist\OpenCamLightgun\OpenCamLightgun.exe
echo La cartella Dist\OpenCamLightgun contiene tutto: si puo' spostare o copiare dove vuoi.
pause
