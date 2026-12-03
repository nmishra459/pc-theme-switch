@echo off
rem One-time setup: lets the theme key switch L-Connect without a UAC prompt
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Setup-ThemeSwitch.ps1"
