@echo off
rem 停掉 3-本地服务 后台模式起的服务。
setlocal
echo.

set PIDFILE=%~dp0.serve.pid
if not exist "%PIDFILE%" (
    echo  没有在跑的后台服务，不用停。
    echo.
    echo  按任意键继续...
    pause >nul
    exit /b 0
)

set /p PID=<"%PIDFILE%"
if "%PID%"=="" (
    echo  PID 文件是空的，顺手清掉。
    del "%PIDFILE%" >nul 2>nul
    echo  按任意键继续...
    pause >nul
    exit /b 1
)

taskkill /PID %PID% /F >nul 2>nul
if errorlevel 1 (
    echo  PID %PID% 已经不在了，清掉记录。
) else (
    echo  已停掉后台服务，PID %PID%。
)

del "%PIDFILE%" >nul 2>nul
del "%~dp0.serve-url.txt" >nul 2>nul
echo.
echo  按任意键继续...
pause >nul
