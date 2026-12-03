# Save-LConnectPreset.ps1 - snapshots the current L-Connect 3 setup (lighting + screens) as a theme preset.
# Set things up the way you want in L-Connect first, then run the matching "Save L-Connect - <theme>.bat".
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('cyanred', 'purple', 'cyan')]
    [string]$Theme
)
Add-Type -AssemblyName PresentationFramework
$folders = @{ cyanred = 'Cyan Red'; purple = 'Purple'; cyan = 'Cyan' }
$live    = 'C:\ProgramData\Lian-Li\L-Connect 3'
$dest    = Join-Path $PSScriptRoot "Presets\$($folders[$Theme])\L-Connect"

$answer = [System.Windows.MessageBox]::Show(
    "Save your CURRENT L-Connect lighting and screens as the $($folders[$Theme]) preset?`n`nThis replaces any earlier $($folders[$Theme]) snapshot.",
    'Save L-Connect preset', 'OKCancel', 'Question')
if ($answer -ne 'OK') { exit 0 }

if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
New-Item -ItemType Directory -Path $dest -Force | Out-Null
foreach ($d in 'profile', 'device', 'settings') {
    robocopy (Join-Path $live $d) (Join-Path $dest $d) /E /R:1 /W:1 /NJH /NJS /NP | Out-Null
}
$n = (Get-ChildItem $dest -Recurse -File).Count
[System.Windows.MessageBox]::Show("Saved $n files to:`n$dest", 'Save L-Connect preset', 'OK', 'Information') | Out-Null
