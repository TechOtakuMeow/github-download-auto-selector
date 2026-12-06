@echo off
rem Speed test. Double-click to run with defaults (all nodes, 1 round, 4 MB sample).
rem Any arguments are passed through, e.g.  speedtest.bat --rounds 2 --sample-mb 8
call "%~dp0_findpy.bat"
if errorlevel 1 exit /b 1

echo.
echo  GitHub auto-accelerate - speed test
echo  Node pool: %~dp0node-pool.json
echo  Default: ALL nodes, full file each, up to about 800 MB worst case.
echo  Slow ones get cut once five good nodes are known. Ctrl+C stops anytime.
echo.

if defined PYARGS (
    %PYEXE% %PYARGS% "%~dp0scripts\speedtest.py" %*
) else (
    "%PYEXE%" "%~dp0scripts\speedtest.py" %*
)

echo.
echo  Done. Results are in speedtest-result.json - skill and browser script both read it.
echo.
pause
