@echo off
title Blender AgX
if not exist "%~dp0install.ps1" (
    echo Extract the whole zip file first, then start install.cmd again.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
