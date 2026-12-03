# One-time ADMIN fix: turns off the OpenRGB *Windows service* (a second OpenRGB that runs as SYSTEM with
# every detector on and grabs the 8.8" screen's LED strip). The ThemeSwitch OpenRGB task keeps doing the work.
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) { Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""; exit }
$themes = Split-Path $PSScriptRoot
$out = @("$(Get-Date -Format s) OpenRGB service fix")
try {
    $procs = Get-CimInstance Win32_Process -Filter "Name='OpenRGB.exe'" | ForEach-Object {
        $par = Get-CimInstance Win32_Process -Filter "ProcessId=$($_.ParentProcessId)" -ErrorAction SilentlyContinue
        "PID $($_.ProcessId) parent=$($par.Name) cmd=$($_.CommandLine)" }
    $out += "OpenRGB processes before:"; $out += $procs
    $svcs = Get-CimInstance Win32_Service | Where-Object { $_.PathName -match 'OpenRGB' -or $_.Name -match 'OpenRGB' -or $_.DisplayName -match 'OpenRGB' }
    if (-not $svcs) { $out += 'No OpenRGB Windows service found.' }
    foreach ($s in $svcs) {
        $out += "Service: $($s.Name) [$($s.DisplayName)] start=$($s.StartMode) state=$($s.State) path=$($s.PathName)"
        Stop-Service -Name $s.Name -Force -ErrorAction SilentlyContinue
        Set-Service -Name $s.Name -StartupType Disabled
        $out += "  -> stopped and disabled"
    }
    # anything OpenRGB still running that isn't ours goes too, then restart cleanly: L-Connect first, OpenRGB after
    Get-Process -Name OpenRGB -ErrorAction SilentlyContinue | Stop-Process -Force
    Get-Process -Name 'L-Connect 3' -ErrorAction SilentlyContinue | Stop-Process -Force
    Stop-Service LConnectServiceWatcher, LConnectService -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    Start-Service LConnectService, LConnectServiceWatcher -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 20
    Start-ScheduledTask -TaskPath '\ThemeSwitch\' -TaskName 'OpenRGB-Server'
    $app = 'C:\Program Files\Lian-Li\L-Connect 3\L-Connect 3.exe'
    if (Test-Path $app) { Start-Process "$env:SystemRoot\explorer.exe" -ArgumentList "`"$app`"" }
    Start-Sleep -Seconds 10
    $out += "OpenRGB processes after: " + ((Get-CimInstance Win32_Process -Filter "Name='OpenRGB.exe'" | ForEach-Object { $_.ProcessId }) -join ', ')
    $log = Get-ChildItem 'C:\ProgramData\Lian-Li\L-Connect 3\logs\L-Connect-Service-*.log' | Sort-Object LastWriteTime | Select-Object -Last 1
    $led = Select-String -Path $log.FullName -Pattern 'Led88Devs has been updated' | Select-Object -Last 1
    $out += "L-Connect LED strip: $($led.Line.Substring(0, [Math]::Min(220, $led.Line.Length)))"
    $theme = (Get-Content (Join-Path $themes 'current-theme.txt') | Select-Object -First 1)
    $names = @{ cyanred = 'Cyan Red'; purple = 'Purple'; cyan = 'Cyan'; bw = 'Black White' }
    $bat = Join-Path $themes ("Theme - " + $names[$theme] + ".bat")
    if (Test-Path $bat) { Start-Process "$env:SystemRoot\explorer.exe" -ArgumentList "`"$bat`""; $out += "Re-applied theme $theme" }
} catch { $out += "ERROR: $_" }
$out | Set-Content -Path (Join-Path $themes 'OpenRGB-service-fix.txt') -Encoding UTF8
