@echo off
rem 交互式建计划任务。最后一步不回 y，就什么都不写进系统。
rem 也可以跳过交互：<本文件> 3 04:30
call "%~dp0_findpy.bat"
if errorlevel 1 exit /b 1

echo.
echo  GitHub 自动挡加速器 - 定时测速
echo  ==========================================
echo  建一个 Windows 计划任务，在后台跑测速。
echo  最后一个问题回 y 之前，什么都不写进系统。
echo.

set "DAYS=%~1"
set "TM=%~2"
if "%~1"=="" set /p DAYS=  隔几天跑一次？[1-30，默认 7]:
if "%~2"=="" set /p TM=  几点开始？[HH:MM，默认 03:00]:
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
    echo  [X] 输入不合法，什么都没改。
    echo  按任意键继续...
    pause >nul
    exit /b 1
)

echo.
set "OK="
set /p OK=  现在就登记进去？[y/N]:
if /i not "%OK:~0,1%"=="y" (
    echo.
    echo  已取消，什么都没改。
    echo  按任意键继续...
    pause >nul
    exit /b 0
)

if defined PYARGS (
    %PYEXE% %PYARGS% "%~dp0scripts\install_schedule.py" --every-days %DAYS% --time %TM% --yes
) else (
    "%PYEXE%" "%~dp0scripts\install_schedule.py" --every-days %DAYS% --time %TM% --yes
)

echo.
echo  建好了。以后要撤掉：
echo    schtasks /Delete /TN GitHubDownloadSelector-Speedtest /F
echo.
echo  按任意键继续...
pause >nul
