# Toggle-Lights.ps1 - Stream Deck lights key. Turns every RGB light off (fans, Strimers, AIO ring,
# RAM, keyboard, motherboard) or back on in the current theme. The two screens keep their images.
$ErrorActionPreference = 'Continue'
$flag  = Join-Path $PSScriptRoot 'lights-off.flag'
$log   = Join-Path $PSScriptRoot 'Switch-Theme.log'
$theme = 'cyanred'
$cur   = Join-Path $PSScriptRoot 'current-theme.txt'
if (Test-Path $cur) { $theme = (Get-Content $cur -Raw).Trim() }
if ($theme -notin 'cyanred', 'purple', 'cyan', 'bw') { $theme = 'cyanred' }

$mutex = New-Object System.Threading.Mutex($false, 'Local\ThemeSwitch')
try { [void]$mutex.WaitOne(30000) } catch [System.Threading.AbandonedMutexException] { }

$py = (Get-Command py.exe -ErrorAction SilentlyContinue).Source
$pyPre = @('-3')
if (-not $py) { $py = (Get-Command python.exe -ErrorAction SilentlyContinue).Source; $pyPre = @() }

$turnOff = -not (Test-Path $flag)
$presetNames = @{ cyanred = 'Cyan Red'; purple = 'Purple'; cyan = 'Cyan'; bw = 'Black White' }
$presetDir = Join-Path $PSScriptRoot ("Presets\" + $presetNames[$theme])
$orgbArgs  = $pyPre + @("`"$(Join-Path $PSScriptRoot 'OpenRGB\orgb.py')`"", 'apply', $(if ($turnOff) { 'off' } else { $theme }))
$lcArgs    = $pyPre + @("`"$(Join-Path $PSScriptRoot 'LConnect\lconnect_apply.py')`"", "`"$presetDir`"", $theme, '--no-wait')
if ($turnOff) { $lcArgs += '--off'; New-Item -ItemType File -Path $flag -Force | Out-Null } else { Remove-Item $flag -ErrorAction SilentlyContinue }

if ($py) {
    $o = Start-Process -FilePath $py -ArgumentList $orgbArgs -WindowStyle Hidden -PassThru
    $l = Start-Process -FilePath $py -ArgumentList $lcArgs -WindowStyle Hidden -PassThru
    $o.WaitForExit(15000) | Out-Null; $l.WaitForExit(30000) | Out-Null
}
"$(Get-Date -Format s)  [$theme] lights $(if ($turnOff) { 'OFF' } else { 'ON' })" | Add-Content -Path $log
try { $mutex.ReleaseMutex() } catch { }
