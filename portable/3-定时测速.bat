@echo off
rem Interactive schedule setup. Nothing is written to the system until you confirm at the end.
rem Optional non-interactive form:  schedule.bat 3 04:30
call "%~dp0_findpy.bat"
if errorlevel 1 exit /b 1

echo.
echo  GitHub auto-accelerate - scheduled speed test
echo  ============================================
echo  Registers a Windows task that runs the speed test in the background.
echo  Nothing is written until you answer y at the last question.
echo.

set "DAYS=%~1"
set "TM=%~2"
if "%~1"=="" set /p DAYS=  Run every how many days? [1-30, default 7]:
if "%~2"=="" set /p TM=  Start at what time? [HH:MM, default 03:00]:
if not defined DAYS set "DAYS=7"
if not defined TM set "TM=03:00"

echo.
if defined PYARGS (
    %PYEXE% %PYARGS% "%~dp0scripts\install_schedule.py" --every-days %DAYS% --time %TM%
) else (
    "%PYEXE%" "%~dp0scripts\install_schedule.py" --every-days %DAYS% --time %TM%
)
if errorlevel 1 (
    echo.
    echo  [!] That input was rejected. Nothing has been changed.
    pause
    exit /b 1
)

echo.
set "OK="
set /p OK=  Register it now? [y/N]:
if /i not "%OK:~0,1%"=="y" (
    echo.
    echo  Cancelled. Nothing was changed.
    pause
    exit /b 0
)

if defined PYARGS (
    %PYEXE% %PYARGS% "%~dp0scripts\install_schedule.py" --every-days %DAYS% --time %TM% --yes
) else (
    "%PYEXE%" "%~dp0scripts\install_schedule.py" --every-days %DAYS% --time %TM% --yes
)

echo.
echo  Done. To remove it later:
echo    schtasks /Delete /TN GitHubDownloadSelector-Speedtest /F
echo.
pause
