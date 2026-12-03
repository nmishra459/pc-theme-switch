# Toggle-Wallpaper.ps1 - Stream Deck wallpaper key. Pauses or resumes Wallpaper Engine on both monitors.
$flag = Join-Path $PSScriptRoot 'wallpaper-paused.flag'
$we   = 'C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine\wallpaper64.exe'
if (-not (Get-Process -Name wallpaper64, wallpaper32 -ErrorAction SilentlyContinue)) {
    Remove-Item $flag -ErrorAction SilentlyContinue; exit      # not running: nothing to pause
}
if (Test-Path $flag) {
    Start-Process -FilePath $we -ArgumentList '-control play' -WindowStyle Hidden -Wait
    Remove-Item $flag -ErrorAction SilentlyContinue
} else {
    Start-Process -FilePath $we -ArgumentList '-control pause' -WindowStyle Hidden -Wait
    New-Item -ItemType File -Path $flag -Force | Out-Null
}
