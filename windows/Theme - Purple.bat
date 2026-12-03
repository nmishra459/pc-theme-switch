@echo off
rem Switch everything to the Purple theme (Wallpaper Engine + desktop wallpaper)
start "" "%SystemRoot%\System32\conhost.exe" --headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Switch-Theme.ps1" -Theme purple
