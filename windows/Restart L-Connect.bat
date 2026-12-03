@echo off
rem Restarts L-Connect's background service (no admin prompt) and re-applies the current theme.
rem Use this if the 8.8" screen edge is stuck on rainbow or the fans stop responding.
cd /d "%~dp0"
set /p THEME=<current-theme.txt
set TASK=\ThemeSwitch\LConnect-%THEME%
schtasks /query /tn "%TASK%" >nul 2>&1 || set TASK=\ThemeSwitch\LConnect-cyanred
echo Restarting L-Connect (theme %THEME%) ...
schtasks /run /tn "%TASK%" >nul
timeout /t 45 /nobreak >nul
start "" /min "C:\Windows\System32\conhost.exe" --headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Switch-Theme.ps1" -Theme %THEME%
