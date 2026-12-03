# Apply-LConnectPreset.ps1 - restores a saved L-Connect 3 configuration (lighting + screens).
# Runs ELEVATED via the \ThemeSwitch\LConnect-<theme> scheduled task created by Setup.
# Installed copy lives in C:\ProgramData\ThemeSwitch (admin-only write), not in Pictures.
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('cyanred', 'purple', 'cyan')]
    [string]$Theme
)

$folders = @{ cyanred = 'Cyan Red'; purple = 'Purple'; cyan = 'Cyan' }
$user    = (Get-Content -Path (Join-Path $PSScriptRoot 'user-profile.txt') -ErrorAction Stop).Trim()
$presets = Join-Path $user 'Pictures\Themes\Presets'
$src     = Join-Path $presets "$($folders[$Theme])\L-Connect"
$dst     = 'C:\ProgramData\Lian-Li\L-Connect 3'
$app     = 'C:\Program Files\Lian-Li\L-Connect 3\L-Connect 3.exe'
$log     = Join-Path $presets 'Apply-LConnectPreset.log'

function Log($m) { "$(Get-Date -Format s)  [$Theme] $m" | Add-Content -Path $log }

if (-not (Test-Path (Join-Path $src 'device'))) { Log "No saved preset at $src - skipping"; exit 0 }

$wasRunning = $true
try {
    # 1. Stop the app and both services so nothing rewrites the config while we swap it
    $wasRunning = [bool](Get-Process -Name 'L-Connect 3' -ErrorAction SilentlyContinue)
    Get-Process -Name 'L-Connect 3' -ErrorAction SilentlyContinue | Stop-Process -Force
    foreach ($s in 'LConnectServiceWatcher', 'LConnectService') {
        Stop-Service -Name $s -Force -ErrorAction SilentlyContinue
    }
    $deadline = (Get-Date).AddSeconds(20)
    while ((Get-Service LConnectService, LConnectServiceWatcher -ErrorAction SilentlyContinue | Where-Object Status -ne 'Stopped') -and (Get-Date) -lt $deadline) {
        Start-Sleep -Milliseconds 500
    }

    # 2. Keep a copy of whatever was active, in case a restore goes wrong
    $last = Join-Path $presets '_before-last-switch\L-Connect'
    if (Test-Path $last) { Remove-Item $last -Recurse -Force }
    New-Item -ItemType Directory -Path $last -Force | Out-Null
    foreach ($d in 'profile', 'device', 'settings') { robocopy (Join-Path $dst $d) (Join-Path $last $d) /E /R:1 /W:1 /NJH /NJS /NP | Out-Null }

    # 3. Copy the preset over the live config (overwrite only; nothing is deleted)
    foreach ($d in 'profile', 'device', 'settings') {
        robocopy (Join-Path $src $d) (Join-Path $dst $d) /E /IS /IT /R:1 /W:1 /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "robocopy failed for $d (code $LASTEXITCODE)" }
    }
    Log 'Config restored'
}
catch {
    Log "ERROR: $_"
}
finally {
    # 4. Always bring L-Connect back up, even if the copy failed
    foreach ($s in 'LConnectService', 'LConnectServiceWatcher') {
        Start-Service -Name $s -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2
    # Relaunch from this (already elevated) task so Windows doesn't show a UAC prompt,
    # then close its window - with "minimize to tray on close" it drops into the tray.
    if ($wasRunning -and (Test-Path $app)) {
        $p = Start-Process -FilePath $app -WorkingDirectory (Split-Path $app) -WindowStyle Minimized -PassThru
        $deadline = (Get-Date).AddSeconds(40)
        while ((Get-Date) -lt $deadline) {
            Start-Sleep -Milliseconds 500
            $p.Refresh()
            if ($p.HasExited -or $p.MainWindowHandle -ne [IntPtr]::Zero) { break }
        }
        if (-not $p.HasExited -and $p.MainWindowHandle -ne [IntPtr]::Zero) {
            Start-Sleep -Seconds 4
            $p.CloseMainWindow() | Out-Null
        }
    }
    Log 'L-Connect restarted'
}
