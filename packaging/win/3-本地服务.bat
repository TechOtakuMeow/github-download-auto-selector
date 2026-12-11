@echo off
rem 本机测速结果服务，给浏览器油猴脚本取数据用。
rem   双击            问端口和运行方式
rem   <本文件> 8899   只给端口
rem   <本文件> 8899 2 端口 + 方式（1 前台，2 后台）
rem 方式 2 完全没有窗口，用旁边的 4-停止服务 关掉。
setlocal
call "%~dp0_findpy.bat"
if errorlevel 1 exit /b 1

echo.
echo  GitHub 自动挡加速器 - 本机结果服务
echo  只监听 127.0.0.1，不上传任何东西。
echo.

set PORT=8899
if not "%~1"=="" set PORT=%~1
if not "%~1"=="" goto PICK_MODE

echo  端口：这个服务在本机开的门牌号，浏览器脚本按它取数据，外网进不来。
echo  默认 8899，直接回车即可。
echo  只有提示「端口用不了」时才需要换，9000-9999 随便挑，换完会打印新地址。
echo.
set /p PORTAINPUT=  端口（回车 = 8899）:
if not defined PORTAINPUT goto PICK_MODE
rem 只接受纯数字：含任何其他字符就退回默认端口
for /f "delims=0123456789" %%a in ("%PORTAINPUT%") do goto PICK_MODE
set PORT=%PORTAINPUT%

:PICK_MODE
set MODE=1
if not "%~2"=="" set MODE=%~2
if not "%~2"=="" goto RUN

echo.
echo  1^) 前台：占一个窗口，能看到地址，关掉窗口就停
echo  2^) 后台：没有窗口，用 4-停止服务 关掉
set /p MODEINPUT=  选哪个（1 前台 / 2 后台，回车 = 1）:
if "%MODEINPUT:~0,1%"=="2" set MODE=2

:RUN
echo.
if "%MODE%"=="2" goto BACKGROUND

if defined PYARGS (
    %PYEXE% %PYARGS% "%~dp0scripts\serve_result.py" --port %PORT%
) else (
    "%PYEXE%" "%~dp0scripts\serve_result.py" --port %PORT%
)
goto END

:BACKGROUND
rem pythonw.exe 没有控制台，所以服务跑起来看不见窗口。
set "PYEXEW="
for %%F in ("%PYEXE%") do (
    if /i "%%~nxF"=="python.exe" if exist "%%~dpFpythonw.exe" set "PYEXEW=%%~dpFpythonw.exe"
)
if not defined PYEXEW if /i "%PYEXE%"=="py" set "PYEXEW=pyw"
if not defined PYEXEW (
    echo  [X] 这个 Python 没带 pythonw.exe，跑不了无窗口模式。
    echo      再来一次，选 1^) 前台。
    goto END
)

del "%~dp0.serve-url.txt" >nul 2>nul
del "%~dp0.serve.pid" >nul 2>nul

start "" "%PYEXEW%" %PYARGS% "%~dp0scripts\serve_result.py" --port %PORT% --log "%~dp0serve.log" --pid "%~dp0.serve.pid"

rem 等它把端口绑上，再把地址读出来显示。
ping -n 3 127.0.0.1 >nul
if exist "%~dp0.serve-url.txt" (
    echo  已在后台跑起来，没有窗口。地址：
    type "%~dp0.serve-url.txt"
    echo(
    echo  把它填进油猴菜单「本机结果地址」。
    echo  要停就双击旁边的 4-停止服务。
) else (
    echo  [X] 没起来。看同目录的 serve.log。
)

:END
echo.
echo  按任意键继续...
pause >nul
