@echo off
rem Double-click this file to open Manim-Claw. The first time, it gets everything that the app needs.
cd /d "%~dp0"
if not exist "engine\app.py" goto zipped
if not exist ".runtime\ready-2026.12-2" call "tools\first-start.cmd"
if not exist ".runtime\ready-2026.12-2" exit /b 1
start "" ".runtime\python\pythonw.exe" "engine\app.py"
exit /b 0

:zipped
echo.
echo   This file needs the others that came with it.
echo   Right-click the ZIP file, choose "Extract All", and open Manim-Claw in the new folder.
echo.
pause
exit /b 1
