@echo off
rem Locate a usable python.exe and export PYEXE (+PYARGS if it needs an extra flag).
rem Order: WorkBuddy bundled -> DeepSeekHarness bundled -> PATH -> py launcher.
rem No setlocal on purpose: the caller needs these variables after we return.

set "PYEXE="
set "PYARGS="

rem Python prints UTF-8; switch the console to match so Chinese is not mojibake.
chcp 65001 >nul 2>nul
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

rem 0) Runtime that ships inside the full build. Nothing else can beat it.
if exist "%~dp0python\python.exe" set "PYEXE=%~dp0python\python.exe"

rem 1) WorkBuddy bundled Python. "versions\current" is a text file with the active version name.
set "WB=%USERPROFILE%\.workbuddy\binaries\python\versions"
if exist "%WB%\current" set /p WBCUR=<"%WB%\current"
if not defined PYEXE if defined WBCUR if exist "%WB%\%WBCUR%\python.exe" set "PYEXE=%WB%\%WBCUR%\python.exe"
if not defined PYEXE for /d %%d in ("%WB%\*") do (
    if not defined PYEXE if exist "%%~d\python.exe" set "PYEXE=%%~d\python.exe"
)

rem 2) DeepSeekHarness primary runtime, if that tool is installed.
if not defined DSH set "DSH=%DSH_HOME%"
if not defined DSH set "DSH=%USERPROFILE%\.dsh"
if not defined PYEXE if exist "%DSH%\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" set "PYEXE=%DSH%\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"

rem 3) Whatever is on PATH.
if not defined PYEXE for %%c in (python.exe python3.exe) do (
    if not defined PYEXE for /f "delims=" %%p in ('where %%c 2^>nul') do (
        if not defined PYEXE set "PYEXE=%%p"
    )
)

rem 4) The py launcher that ships with python.org installs.
if not defined PYEXE (
    py -3 --version >nul 2>nul && set "PYEXE=py" && set "PYARGS=-3"
)

if not defined PYEXE (
    echo.
    echo [!] No Python found on this machine.
    echo     Looked in: WorkBuddy bundled, DeepSeekHarness bundled, PATH, py launcher.
    echo.
    echo     Install one, then run this file again:
    echo       winget install Python.Python.3.12
    echo.
    echo     Or use the portable build that ships its own Python.
    echo.
    pause
    exit /b 1
)
exit /b 0
