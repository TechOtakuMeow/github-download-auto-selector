@echo off
rem Stop the background result server started by the local-service script (mode 2).
setlocal
echo.

set PIDFILE=%~dp0.serve.pid
if not exist "%PIDFILE%" (
    echo  No background server recorded. Nothing to stop.
    echo.
    pause
    exit /b 0
)

set /p PID=<"%PIDFILE%"
if "%PID%"=="" (
    echo  PID file is empty, cleaning up.
    del "%PIDFILE%" >nul 2>nul
    pause
    exit /b 1
)

taskkill /PID %PID% /F >nul 2>nul
if errorlevel 1 (
    echo  PID %PID% is not running any more. Cleaning up.
) else (
    echo  Stopped the background server, PID %PID%.
)

del "%PIDFILE%" >nul 2>nul
del "%~dp0.serve-url.txt" >nul 2>nul
echo.
pause
