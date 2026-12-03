@echo off
start "" "C:\Windows\System32\conhost.exe" --headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Switch-Theme.ps1" -Theme bw
