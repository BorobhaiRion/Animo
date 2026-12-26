@echo off
rem Gets Python, Manim and the program that runs the AI. Manim-Claw.cmd calls this on the first start.
rem Everything goes into the folder .runtime next to it. Nothing is installed in Windows, and no administrator is needed.
setlocal
cd /d "%~dp0.."
title Manim-Claw
rem Windows cannot open files with very long paths, and the longest one in here has 150 letters.
set "HERE=%CD%"
if not "%HERE:~95,1%"=="" goto toolong
set "PYTHON=.runtime\python\python.exe"
set "FILE=.runtime\downloads\cpython-3.13.18+20261215-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
set "FROM=https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%%2B20261215-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
set "SUM=8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932"

echo.
echo   Welcome to Manim-Claw.
echo.
echo   The first start gets everything that the app needs, about 200 MB.
echo   This happens once and takes a few minutes. You need an internet connection.
echo   The app opens by itself when it is ready. Please leave this window open.
echo.

if exist ".runtime\python\unpacked-20261215" goto parts
if not exist ".runtime\downloads" mkdir ".runtime\downloads"
call :check && goto unpack
echo   Step 1 of 3: Python
"%SystemRoot%\System32\curl.exe" --location --fail --silent --show-error --retry 5 --retry-delay 3 --output "%FILE%" "%FROM%" || goto failed
call :check || goto damaged
:unpack
"%SystemRoot%\System32\tar.exe" -xf "%FILE%" -C ".runtime" || goto failed
echo done> ".runtime\python\unpacked-20261215"

:parts
"%PYTHON%" tools\setup_engine.py engine --friendly || goto failed
exit /b 0

:check
if not exist "%FILE%" exit /b 1
"%SystemRoot%\System32\certutil.exe" -hashfile "%FILE%" SHA256 | "%SystemRoot%\System32\findstr.exe" /i /c:"%SUM%" >nul
exit /b %errorlevel%

:toolong
echo.
echo   This folder is too deep inside other folders for Windows:
echo   "%HERE%"
echo   Move it to a shorter place, for example into Documents, then double-click Manim-Claw again.
echo.
if not defined CLAW_TEST pause
exit /b 1

:damaged
del "%FILE%"
:failed
echo.
echo   The setup could not finish. Check your internet connection and free disk space,
echo   then double-click Manim-Claw again. It continues where it stopped.
echo.
if not defined CLAW_TEST pause
exit /b 1
