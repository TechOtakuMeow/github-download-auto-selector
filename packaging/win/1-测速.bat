@echo off
rem 测速。双击就是全部节点、1 轮、每个都跑完整测试文件。
rem 参数原样传给测速脚本，例如：<本文件> --rounds 2 --sample-mb 8
call "%~dp0_findpy.bat"
if errorlevel 1 exit /b 1

echo.
echo  GitHub 自动挡加速器 - 测速
echo  节点池：%~dp0node-pool.json
echo  默认：全部节点、每个跑完整文件，最坏约 800 MB 流量。
echo  凑够 5 个快的之后，慢的会被提前掐断。Ctrl+C 随时停。
echo  真正下载前会先问一次 Y/N，打开不会直接开跑。
echo.

if defined PYARGS (
    %PYEXE% %PYARGS% "%~dp0scripts\speedtest.py" %*
) else (
    "%PYEXE%" "%~dp0scripts\speedtest.py" %*
)

echo.
echo  跑完了。结果写在 speedtest-result.json，skill 和油猴脚本读的都是它。
echo.
echo  按任意键继续...
pause >nul
