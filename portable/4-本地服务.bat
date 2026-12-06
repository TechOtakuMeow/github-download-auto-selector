@echo off
rem Local result server for the browser userscript.
rem   double-click      ask for port and mode
rem   ...bat 8899       port only
rem   ...bat 8899 2     port + mode (1 foreground, 2 background)
rem Mode 2 has no window at all; stop it with the stop script next to this one.
setlocal
call "%~dp0_findpy.bat"
if errorlevel 1 exit /b 1

echo.
echo  GitHub auto-accelerate - local result server
echo  Only listens on 127.0.0.1. Nothing is uploaded.
echo.

set PORT=8899
if not "%~1"=="" set PORT=%~1
if "%~1"=="" (
    set /p INPUT=  Port [8899]: 
    if not "%INPUT%"=="" echo %INPUT%| findstr /r "^[0-9][0-9]*$" >nul && set PORT=%INPUT%
)

set MODE=1
if not "%~2"=="" set MODE=%~2
if "%~2"=="" (
    echo.
    echo  1^) Foreground - you see the address, closing the window stops it
    echo  2^) Background - no window, stop it with the stop script
    set /p INPUT=  Choose [1]: 
    if "%INPUT:~0,1%"=="2" set MODE=2
)

echo.
if "%MODE%"=="2" goto BACKGROUND

if defined PYARGS (
    %PYEXE% %PYARGS% "%~dp0scripts\serve_result.py" --port %PORT%
) else (
    "%PYEXE%" "%~dp0scripts\serve_result.py" --port %PORT%
)
goto END

:BACKGROUND
rem pythonw.exe has no console, so the server runs without any window.
set "PYEXEW="
for %%F in ("%PYEXE%") do (
    if /i "%%~nxF"=="python.exe" if exist "%%~dpFpythonw.exe" set "PYEXEW=%%~dpFpythonw.exe"
)
if not defined PYEXEW if /i "%PYEXE%"=="py" set "PYEXEW=pyw"
if not defined PYEXEW (
    echo  [!] This Python has no pythonw.exe, so it cannot run without a window.
    echo      Run again and choose 1^) Foreground.
    goto END
)

del "%~dp0.serve-url.txt" >nul 2>nul
del "%~dp0.serve.pid" >nul 2>nul

start "" "%PYEXEW%" %PYARGS% "%~dp0scripts\serve_result.py" --port %PORT% --log "%~dp0serve.log" --pid "%~dp0.serve.pid"

rem Give it a moment to bind, then show the address it wrote.
ping -n 3 127.0.0.1 >nul
if exist "%~dp0.serve-url.txt" (
    echo  Running in the background, no window. Address:
    type "%~dp0.serve-url.txt"
    echo(
    echo  Paste it into the userscript menu: Local result address.
    echo  To stop: run the stop script next to this one.
) else (
    echo  [!] It did not start. Check serve.log next to this file.
)

:END
echo.
pause
