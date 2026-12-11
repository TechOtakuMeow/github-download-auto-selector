@echo off
rem 找一个能用的 python.exe，导出 PYEXE（需要额外参数时再导出 PYARGS）。
rem 顺序：包内 python\ -> WorkBuddy 自带 -> DeepSeekHarness 自带 -> PATH -> py 启动器。
rem 故意不 setlocal：调用方返回后还要用这两个变量。

set "PYEXE="
set "PYARGS="

rem Python 的 stdio 按 UTF-8 走（管道、日志都统一）；控制台由 Windows 自己解码，中文不会乱。
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

rem 0) full 包里自带的运行时，别的都抢不过它。
if exist "%~dp0python\python.exe" set "PYEXE=%~dp0python\python.exe"

rem 1) WorkBuddy 自带的 Python。"versions\current" 里是当前版本名。
set "WB=%USERPROFILE%\.workbuddy\binaries\python\versions"
if exist "%WB%\current" set /p WBCUR=<"%WB%\current"
if not defined PYEXE if defined WBCUR if exist "%WB%\%WBCUR%\python.exe" set "PYEXE=%WB%\%WBCUR%\python.exe"
if not defined PYEXE for /d %%d in ("%WB%\*") do (
    if not defined PYEXE if exist "%%~d\python.exe" set "PYEXE=%%~d\python.exe"
)

rem 2) DeepSeekHarness 自带的运行时，装了才有。
if not defined DSH set "DSH=%DSH_HOME%"
if not defined DSH set "DSH=%USERPROFILE%\.dsh"
if not defined PYEXE if exist "%DSH%\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" set "PYEXE=%DSH%\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"

rem 3) PATH 上的 python。
if not defined PYEXE for %%c in (python.exe python3.exe) do (
    if not defined PYEXE for /f "delims=" %%p in ('where %%c 2^>nul') do (
        if not defined PYEXE set "PYEXE=%%p"
    )
)

rem 4) python.org 安装包带的 py 启动器。
if not defined PYEXE (
    py -3 --version >nul 2>nul && set "PYEXE=py" && set "PYARGS=-3"
)

if not defined PYEXE (
    echo.
    echo [X] 这台机器上没找到 Python。
    echo     找过：包内 python\、WorkBuddy 自带、DeepSeekHarness 自带、PATH、py 启动器。
    echo.
    echo     装一个再双击一次：
    echo       winget install Python.Python.3.12
    echo.
    echo     或者换 -full 版，那个自带 Python。
    echo.
    echo  按任意键继续...
    pause >nul
    exit /b 1
)
exit /b 0
