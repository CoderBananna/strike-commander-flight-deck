@echo off
setlocal
cd /d "%~dp0"
if not exist "profile\ROUTE.COM" call "Prepare on Windows.cmd"
if not exist "profile\ROUTE.COM" exit /b 1
cd /d "%~dp0profile\DOSBOX" || exit /b 1
if exist "..\FDPRINT.REQ" del "..\FDPRINT.REQ"
set "SDL_VIDEODRIVER=windib"
"DOSBox.exe" -conf dosbox.conf -noconsole
if not exist "..\FDPRINT.REQ" exit /b
set "PAGE=0"
for %%i in (0 1 2 3 4 5 6 7) do (
  findstr /x /c:"print%%i" "..\FDPRINT.REQ" >nul && set "PAGE=%%i"
)
cd /d "%~dp0"
py -3 -I flight.py controls --print --page %PAGE%
if errorlevel 1 start "" "Controls.html"
