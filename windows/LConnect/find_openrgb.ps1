# Read-only: lists every OpenRGB process and everything that starts OpenRGB automatically.
$o = @("$(Get-Date -Format s) OpenRGB lookup")
$o += '--- Running OpenRGB processes'
Get-CimInstance Win32_Process -Filter "Name='OpenRGB.exe'" | ForEach-Object {
  $par = Get-CimInstance Win32_Process -Filter "ProcessId=$($_.ParentProcessId)" -ErrorAction SilentlyContinue
  $o += "PID $($_.ProcessId)  path=$($_.ExecutablePath)  cmd=$($_.CommandLine)  parent=$($par.Name)($($_.ParentProcessId))"
}
$o += '--- Run keys'
foreach ($k in 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run','HKLM:\Software\Microsoft\Windows\CurrentVersion\Run','HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run') {
  $p = Get-ItemProperty -Path $k -ErrorAction SilentlyContinue
  if ($p) { $p.PSObject.Properties | Where-Object { $_.Name -notmatch '^PS' } | ForEach-Object { $o += "$k : $($_.Name) = $($_.Value)" } }
}
$o += '--- Startup folders'
foreach ($f in "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup","$env:ProgramData\Microsoft\Windows\Start Menu\Programs\StartUp") {
  Get-ChildItem $f -ErrorAction SilentlyContinue | ForEach-Object {
    $t = ''; if ($_.Extension -eq '.lnk') { $s = (New-Object -ComObject WScript.Shell).CreateShortcut($_.FullName); $t = " -> $($s.TargetPath) $($s.Arguments)" }
    $o += "$($_.FullName)$t"
  }
}
$o += '--- Scheduled tasks mentioning OpenRGB'
Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object { ($_.Actions | ForEach-Object { "$($_.Execute) $($_.Arguments)" }) -match 'OpenRGB' } | ForEach-Object {
  $o += "$($_.TaskPath)$($_.TaskName) : " + (($_.Actions | ForEach-Object { "$($_.Execute) $($_.Arguments)" }) -join ' ; ')
}
$o += '--- OpenRGB installs / configs'
foreach ($p in 'C:\Program Files\OpenRGB','C:\Program Files (x86)\OpenRGB',"$env:LOCALAPPDATA\OpenRGB","$env:APPDATA\OpenRGB") { if (Test-Path $p) { $o += "exists: $p" } }
Get-ChildItem -Path "$env:USERPROFILE\Downloads","$env:USERPROFILE\Desktop","$env:USERPROFILE\Documents" -Filter OpenRGB.exe -Recurse -Depth 3 -ErrorAction SilentlyContinue | ForEach-Object { $o += "found exe: $($_.FullName)" }
$o | Set-Content -Path (Join-Path (Split-Path $PSScriptRoot) 'OpenRGB-lookup.txt') -Encoding UTF8
