@echo off
rem Builds Dist\OpenCamLightgun with OpenCamLightgun.exe and everything it needs
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe ( echo Run install.bat first & pause & exit /b 1 )
echo Installing the application packages and PyInstaller...
.venv\Scripts\python -m pip install --find-links wheels -r requirements-app.txt
if errorlevel 1 ( echo [ERROR] package installation & pause & exit /b 1 )
.venv\Scripts\python -m PyInstaller --noconfirm --windowed --name OpenCamLightgun --icon "%~dp0assets\opencam.ico" --distpath build\out --workpath build --specpath build --paths "%~dp0src" "%~dp0src\OpenCamLightgun.py"
if errorlevel 1 ( echo [ERROR] exe build & pause & exit /b 1 )
rem Updates only the program: logs, settings, game list and covers already in Dist are kept
tasklist /FI "IMAGENAME eq OpenCamLightgun.exe" | find /I "OpenCamLightgun.exe" >nul && ( echo [ERROR] OpenCam Lightgun is running: close it from the tray and try again & pause & exit /b 1 )
robocopy build\out\OpenCamLightgun\_internal Dist\OpenCamLightgun\_internal /MIR /NFL /NDL /NJH /NJS >nul
if errorlevel 8 ( echo [ERROR] copying the libraries to Dist & pause & exit /b 1 )
copy /Y build\out\OpenCamLightgun\OpenCamLightgun.exe Dist\OpenCamLightgun\ >nul
if errorlevel 1 ( echo [ERROR] copying the exe to Dist & pause & exit /b 1 )
if not exist Dist\OpenCamLightgun\config mkdir Dist\OpenCamLightgun\config
copy /Y config\default.json Dist\OpenCamLightgun\config\ >nul
if not exist Dist\OpenCamLightgun\config\local.json if exist config\local.json copy /Y config\local.json Dist\OpenCamLightgun\config\ >nul
xcopy /E /I /Y reshade Dist\OpenCamLightgun\reshade >nul
if exist covers xcopy /E /I /Y /D covers Dist\OpenCamLightgun\covers >nul
if not exist Dist\OpenCamLightgun\logs mkdir Dist\OpenCamLightgun\logs
copy /Y docs\APP.md Dist\OpenCamLightgun\README.md >nul
copy /Y docs\THIRD_PARTY_NOTICES.md Dist\OpenCamLightgun\ >nul
echo.
echo Done: Dist\OpenCamLightgun\OpenCamLightgun.exe
echo The Dist\OpenCamLightgun folder is self-contained: move or copy it anywhere.
pause
