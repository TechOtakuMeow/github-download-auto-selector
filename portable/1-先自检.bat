@echo off
rem Environment check. Run this first if the speed test does not work.
call "%~dp0_findpy.bat"
if errorlevel 1 exit /b 1
if defined PYARGS (
    %PYEXE% %PYARGS% "%~dp0scripts\doctor.py" %*
) else (
    "%PYEXE%" "%~dp0scripts\doctor.py" %*
)
echo.
pause
