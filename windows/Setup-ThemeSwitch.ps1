# Setup-ThemeSwitch.ps1 - ONE-TIME admin setup so the theme key can switch L-Connect without a UAC prompt.
# Run via "Setup (run once as admin).bat".
#  - Installs Apply-LConnectPreset.ps1 into C:\ProgramData\ThemeSwitch (only admins can change it there,
#    so the elevated task can't be hijacked by editing a file in your Pictures folder).
#  - Registers three on-demand scheduled tasks (\ThemeSwitch\LConnect-cyanred / -purple / -cyan)
#    that run that script with highest privileges.

param(
    [string]$UserProfile = $env:USERPROFILE,
    [string]$Account = "$env:USERDOMAIN\$env:USERNAME"
)
$ErrorActionPreference = 'Stop'
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    # Re-launch elevated, passing along who *you* are so the tasks run as you
    Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -UserProfile `"$UserProfile`" -Account `"$Account`""
    exit
}

$installDir = 'C:\ProgramData\ThemeSwitch'
New-Item -ItemType Directory -Path $installDir -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'Apply-LConnectPreset.ps1') -Destination $installDir -Force
Set-Content -Path (Join-Path $installDir 'user-profile.txt') -Value $UserProfile

# Lock the folder: Administrators/SYSTEM full control, everyone else read & execute only
$acl = New-Object System.Security.AccessControl.DirectorySecurity
$acl.SetAccessRuleProtection($true, $false)
$inherit = [System.Security.AccessControl.InheritanceFlags]'ContainerInherit, ObjectInherit'
foreach ($rule in @(
    @('S-1-5-32-544', 'FullControl'),      # Administrators
    @('S-1-5-18',     'FullControl'),      # SYSTEM
    @('S-1-5-32-545', 'ReadAndExecute'))) { # Users
    $sid = New-Object System.Security.Principal.SecurityIdentifier($rule[0])
    $acl.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule($sid, $rule[1], $inherit, 'None', 'Allow')))
}
Set-Acl -Path $installDir -AclObject $acl

$principal = New-ScheduledTaskPrincipal -UserId $Account -LogonType Interactive -RunLevel Highest
$settings  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 5) -MultipleInstances IgnoreNew
foreach ($t in 'cyanred', 'purple', 'cyan') {
    $action = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\conhost.exe" `
        -Argument "--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$installDir\Apply-LConnectPreset.ps1`" -Theme $t"
    Register-ScheduledTask -TaskName "LConnect-$t" -TaskPath '\ThemeSwitch\' -Action $action -Principal $principal -Settings $settings -Force | Out-Null
}

# OpenRGB server: runs elevated (needed for RAM access) at every logon, SDK on 127.0.0.1 only
$orgb = 'C:\Program Files\OpenRGB\OpenRGB.exe'
if (Test-Path $orgb) {
    $orgbAction   = New-ScheduledTaskAction -Execute $orgb -Argument '--server --noautoconnect' -WorkingDirectory (Split-Path $orgb)
    $orgbTrigger  = New-ScheduledTaskTrigger -AtLogOn -User $Account
    $orgbSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
    Register-ScheduledTask -TaskName 'OpenRGB-Server' -TaskPath '\ThemeSwitch\' -Action $orgbAction -Trigger $orgbTrigger -Principal $principal -Settings $orgbSettings -Force | Out-Null
    Get-Process -Name OpenRGB -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-ScheduledTask -TaskPath '\ThemeSwitch\' -TaskName 'OpenRGB-Server'
}

# Re-apply the last theme's keyboard/RAM/motherboard colors after logon (OpenRGB colors don't survive a reboot)
$orgbPy = Join-Path $PSScriptRoot 'OpenRGB\orgb.py'
$reAction   = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\conhost.exe" `
    -Argument "--headless powershell.exe -NoProfile -WindowStyle Hidden -Command `"& py -3 '$orgbPy' apply-current`""
$reTrigger  = New-ScheduledTaskTrigger -AtLogOn -User $Account
$reTrigger.Delay = 'PT30S'
$rePrincipal = New-ScheduledTaskPrincipal -UserId $Account -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'OpenRGB-Reapply' -TaskPath '\ThemeSwitch\' -Action $reAction -Trigger $reTrigger -Principal $rePrincipal -Settings $settings -Force | Out-Null

Add-Type -AssemblyName PresentationFramework
[System.Windows.MessageBox]::Show("Theme switch setup done.`n`nThe Stream Deck theme key can now switch L-Connect (once each theme has a saved preset) and OpenRGB (keyboard, RAM, motherboard).", 'Theme switch setup', 'OK', 'Information') | Out-Null
