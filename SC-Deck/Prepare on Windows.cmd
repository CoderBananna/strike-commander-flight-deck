@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul
if errorlevel 1 goto python
py -3 -I flight.py setup %*
goto end
:python
python -I flight.py setup %*
:end
if errorlevel 1 goto failed
echo Ready. Use Play on Windows or add profile\DOSBOX\DOSBox.exe to Steam.
pause
exit /b 0
:failed
pause

exit /b 1
