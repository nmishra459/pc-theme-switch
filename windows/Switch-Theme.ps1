# Switch-Theme.ps1 - swaps Wallpaper Engine wallpapers and the Windows desktop wallpaper to one theme.
# Usage: powershell -ExecutionPolicy Bypass -File Switch-Theme.ps1 -Theme cyanred|purple|cyan|bw
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('cyanred', 'purple', 'cyan', 'bw')]
    [string]$Theme
)

$ErrorActionPreference = 'Continue'
$weDir    = 'C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine'
$we       = Join-Path $weDir 'wallpaper64.exe'
$projects = Join-Path $weDir 'projects\myprojects'
$pictures = Join-Path $env:USERPROFILE 'Pictures'
$log      = Join-Path $PSScriptRoot 'Switch-Theme.log'

$themes = @{
    cyanred = @{ BlackHole = 'blackhole_cyan_red'; Spaceman = 'spaceman_cyan_red'; Desktop = Join-Path $pictures 'Spaceman Cyan Red 4K.png' }
    purple  = @{ BlackHole = 'blackhole_purple';   Spaceman = 'spaceman_purple';   Desktop = Join-Path $pictures 'Themes\Spaceman Purple 4K.png' }
    cyan    = @{ BlackHole = 'blackhole_cyan';     Spaceman = 'spaceman_cyan';     Desktop = Join-Path $pictures 'Themes\Spaceman Cyan 4K.png' }
    bw      = @{ BlackHole = 'blackhole_bw';       Spaceman = 'spaceman_bw';       Desktop = Join-Path $pictures 'Themes\Spaceman Black White 4K.png' }
}
$t = $themes[$Theme]

function Log($msg) { "$(Get-Date -Format s)  [$Theme] $msg" | Add-Content -Path $log }

function WE([string]$argLine) {
    # Arguments are passed as one raw string so the RAW~(...)~END JSON keeps its quotes.
    Start-Process -FilePath $we -ArgumentList $argLine -WindowStyle Hidden -Wait
}

# Only one switch at a time - a quick double-press waits for the previous one instead of overlapping
$mutex = New-Object System.Threading.Mutex($false, 'Local\ThemeSwitch')
try { [void]$mutex.WaitOne(30000) } catch [System.Threading.AbandonedMutexException] { }

# Picking a theme always turns the lights back on and un-pauses the wallpapers
Remove-Item (Join-Path $PSScriptRoot 'lights-off.flag'), (Join-Path $PSScriptRoot 'wallpaper-paused.flag') -ErrorAction SilentlyContinue
# record the new theme first, so the background RGB check never repaints the old one mid-switch
Set-Content -Path (Join-Path $PSScriptRoot 'current-theme.txt') -Value $Theme

# --- 1. Lights first, so the switch feels instant ---
$py = (Get-Command py.exe -ErrorAction SilentlyContinue).Source
$pyPre = @('-3')
if (-not $py) { $py = (Get-Command python.exe -ErrorAction SilentlyContinue).Source; $pyPre = @() }

# OpenRGB (keyboard, RAM, motherboard) - runs in parallel
$orgbScript = Join-Path $PSScriptRoot 'OpenRGB\orgb.py'
$orgb = $null
if ($py) { $orgb = Start-Process -FilePath $py -ArgumentList ($pyPre + @("`"$orgbScript`"", 'apply', $Theme)) -WindowStyle Hidden -PassThru }

# L-Connect fans, Strimer cables, AIO ring, 8.8" screen - pushed live to the running L-Connect service
$presetNames = @{ cyanred = 'Cyan Red'; purple = 'Purple'; cyan = 'Cyan'; bw = 'Black White' }
$lcScript  = Join-Path $PSScriptRoot 'LConnect\lconnect_apply.py'
$presetDir = Join-Path $PSScriptRoot ("Presets\" + $presetNames[$Theme])
if ($py -and (Test-Path $lcScript) -and (Test-Path $presetDir)) {
    $p = Start-Process -FilePath $py -ArgumentList ($pyPre + @("`"$lcScript`"", "`"$presetDir`"", $Theme, '--no-wait')) -WindowStyle Hidden -Wait -PassThru
    Log "L-Connect lighting + 8.8in screen pushed (exit $($p.ExitCode))"
}
if ($orgb) { $orgb.WaitForExit(15000) | Out-Null; Log "OpenRGB colors applied (exit $($orgb.ExitCode))" }

# --- 2. Wallpaper Engine: main monitor = black hole, side monitor = spaceman ---
if (Test-Path $we) {
    if (-not (Get-Process -Name wallpaper64, wallpaper32 -ErrorAction SilentlyContinue)) {
        Start-Process -FilePath $we
        Start-Sleep -Seconds 6
    }
    WE ("-control openWallpaper -file `"" + (Join-Path $projects "$($t.BlackHole)\project.json") + "`" -location Monitor0")
    WE ("-control openWallpaper -file `"" + (Join-Path $projects "$($t.Spaceman)\project.json") + "`" -location Monitor1")
    Start-Sleep -Seconds 2
    # Per-wallpaper settings: your contrast, volume muted, black-hole clock off
    WE '-control applyProperties -properties RAW~({"wec_e":true,"wec_con":65,"volume":0,"bottomrighttime":false,"time":false})~END -location Monitor0'
    WE '-control applyProperties -properties RAW~({"wec_e":true,"wec_con":73,"volume":0})~END -location Monitor1'
    Log 'Wallpaper Engine set'
} else {
    Log "Wallpaper Engine not found at $we"
}

# --- Windows desktop wallpaper (shows when Wallpaper Engine is closed) ---
if (Test-Path $t.Desktop) {
    Set-ItemProperty -Path 'HKCU:\Control Panel\Desktop' -Name WallpaperStyle -Value '10'   # Fill
    Set-ItemProperty -Path 'HKCU:\Control Panel\Desktop' -Name TileWallpaper  -Value '0'
    Add-Type -Namespace Win32 -Name Wallpaper -MemberDefinition @'
[DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
public static extern bool SystemParametersInfo(int uAction, int uParam, string lpvParam, int fuWinIni);
'@
    # SPI_SETDESKWALLPAPER = 20; SPIF_UPDATEINIFILE | SPIF_SENDCHANGE = 3
    $ok = [Win32.Wallpaper]::SystemParametersInfo(20, 0, $t.Desktop, 3)
    Log "Desktop wallpaper set: $ok"
} else {
    Log "Desktop image missing: $($t.Desktop)"
}

# L-Connect is never restarted: lights, the AIO ring and the 8.8" screen are all changed
# live through its service above. (The old restart-based swap - Apply-LConnectPreset via
# the \ThemeSwitch\LConnect-<theme> tasks - is still installed but no longer used.)
Set-Content -Path (Join-Path $PSScriptRoot 'current-theme.txt') -Value $Theme
# One-time: re-apply the theme's keyboard/RAM colours whenever the PC wakes from sleep
# (a normal per-user task, no admin needed; created the first time this runs)
if ($py -and -not (Get-ScheduledTask -TaskName 'ThemeSwitch-Wake' -ErrorAction SilentlyContinue)) {
    try {
        $orgbPy = Join-Path $PSScriptRoot 'OpenRGB\orgb.py'
        $cls  = Get-CimClass -ClassName MSFT_TaskEventTrigger -Namespace Root/Microsoft/Windows/TaskScheduler
        $trig = New-CimInstance -CimClass $cls -ClientOnly
        $trig.Subscription = "<QueryList><Query Id='0' Path='System'><Select Path='System'>*[System[Provider[@Name='Microsoft-Windows-Power-Troubleshooter'] and (EventID=1)]]</Select></Query></QueryList>"
        $trig.Enabled = $true
        $act  = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\conhost.exe" -Argument ("--headless `"$py`" " + ($pyPre -join ' ') + " `"$orgbPy`" resume")
        $prin = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
        $set  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 5) -MultipleInstances IgnoreNew
        Register-ScheduledTask -TaskName 'ThemeSwitch-Wake' -Action $act -Trigger $trig -Principal $prin -Settings $set -Force | Out-Null
        Log 'Wake task created'
    } catch { Log "Wake task failed: $($_.Exception.Message)" }
}

# Make sure L-Connect owns the 8.8" screen's LED strip (repairs it in the background if not)
$guard = Join-Path $PSScriptRoot 'LConnect\led_guard.py'
if ($py -and (Test-Path $guard)) { Start-Process -FilePath $py -ArgumentList ($pyPre + @("`"$guard`"")) -WindowStyle Hidden }

try { $mutex.ReleaseMutex() } catch { }
