@echo off
rem Double-click this file to open Manim-Claw.
cd /d "%~dp0"
if not exist ".runtime\python\pythonw.exe" (
  echo Manim-Claw is not set up yet. Follow "Try the app" in README.md first.
  pause
  exit /b 1
)
start "" ".runtime\python\pythonw.exe" "engine\app.py"
