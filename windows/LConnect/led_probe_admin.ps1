# One-off ADMIN check of the 8.8" LED strip: briefly stops L-Connect so nothing holds the strip,
# asks the strip for its firmware version (read-only), then starts L-Connect again.
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) { Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""; exit }
$report = Join-Path (Split-Path $PSScriptRoot) 'LED-probe-admin.txt'
$out = @("$(Get-Date -Format s) admin probe")
$src = @'
using System;
using System.Text;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
public static class LedProbe {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern SafeFileHandle CreateFile(string n, uint a, uint s, IntPtr sa, uint c, uint f, IntPtr t);
  [DllImport("winusb.dll", SetLastError=true)] static extern bool WinUsb_Initialize(SafeFileHandle h, ref IntPtr ih);
  [DllImport("winusb.dll", SetLastError=true)] static extern bool WinUsb_Free(IntPtr ih);
  [DllImport("winusb.dll", SetLastError=true)] static extern bool WinUsb_GetDescriptor(IntPtr ih, byte type, byte idx, ushort lang, byte[] b, uint len, ref uint done);
  [DllImport("winusb.dll", SetLastError=true)] static extern bool WinUsb_QueryInterfaceSettings(IntPtr ih, byte alt, byte[] d);
  [DllImport("winusb.dll", SetLastError=true)] static extern bool WinUsb_QueryPipe(IntPtr ih, byte alt, byte idx, byte[] p);
  [DllImport("winusb.dll", SetLastError=true)] static extern bool WinUsb_WritePipe(IntPtr ih, byte pid, byte[] b, uint len, ref uint done, IntPtr ov);
  [DllImport("winusb.dll", SetLastError=true)] static extern bool WinUsb_ReadPipe(IntPtr ih, byte pid, byte[] b, uint len, ref uint done, IntPtr ov);
  [DllImport("winusb.dll", SetLastError=true)] static extern bool WinUsb_SetPipePolicy(IntPtr ih, byte pid, uint pol, uint len, ref uint val);
  static string Hex(byte[] b, int n) { var sb = new StringBuilder(); for (int i = 0; i < n && i < b.Length; i++) sb.Append(b[i].ToString("X2")).Append(' '); return sb.ToString(); }
  public static string Run(string path) {
    var o = new StringBuilder();
    var h = CreateFile(path, 0xC0000000, 3, IntPtr.Zero, 3, 0x40000080, IntPtr.Zero);
    if (h.IsInvalid) return "  OPEN FAILED, error " + Marshal.GetLastWin32Error() + " (5 or 32 = another program has it open)\n";
    o.Append("  Opened OK (nothing else is holding it)\n");
    IntPtr ih = IntPtr.Zero;
    if (!WinUsb_Initialize(h, ref ih)) { o.Append("  WinUsb_Initialize failed, error " + Marshal.GetLastWin32Error() + "\n"); h.Close(); return o.ToString(); }
    uint n = 0; var dd = new byte[18];
    bool ok = WinUsb_GetDescriptor(ih, 1, 0, 0, dd, 18, ref n);
    o.AppendFormat("  Device descriptor ok={0}: {1}\n", ok, Hex(dd, (int)n));
    var cd = new byte[255]; n = 0;
    ok = WinUsb_GetDescriptor(ih, 2, 0, 0, cd, 255, ref n);
    o.AppendFormat("  Config descriptor ok={0} ({1} bytes): {2}\n", ok, n, Hex(cd, (int)n));
    var ifd = new byte[9];
    ok = WinUsb_QueryInterfaceSettings(ih, 0, ifd);
    int eps = ifd[4];
    o.AppendFormat("  Interface ok={0} endpoints={1} class={2:X2}\n", ok, eps, ifd[5]);
    byte pin = 0, pout = 0;
    for (byte i = 0; i < eps; i++) {
      var p = new byte[8];
      WinUsb_QueryPipe(ih, 0, i, p);
      o.AppendFormat("    pipe {0:X2} type {1} max {2}\n", p[4], p[0], p[5] | (p[6] << 8));
      if ((p[4] & 0x80) != 0) pin = p[4]; else pout = p[4];
    }
    if (pin != 0 && pout != 0) {
      uint t = 1500; WinUsb_SetPipePolicy(ih, pin, 3, 4, ref t); WinUsb_SetPipePolicy(ih, pout, 3, 4, ref t);
      var buf = new byte[64]; buf[0] = 16; n = 0;
      ok = WinUsb_WritePipe(ih, pout, buf, 64, ref n, IntPtr.Zero);
      o.AppendFormat("  Sent firmware-version request: {0} ({1} bytes) err {2}\n", ok, n, ok ? 0 : Marshal.GetLastWin32Error());
      var rb = new byte[64]; n = 0;
      ok = WinUsb_ReadPipe(ih, pin, rb, 64, ref n, IntPtr.Zero);
      o.AppendFormat("  Reply: {0} ({1} bytes) err {2}: {3}\n", ok, n, ok ? 0 : Marshal.GetLastWin32Error(), Hex(rb, 8));
    }
    WinUsb_Free(ih); h.Close();
    return o.ToString();
  }
}
'@
Add-Type -TypeDefinition $src
$guid = '{1d4b2365-4749-48ea-b38a-7c6fdddd7e26}'
$d = Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match 'VID_0416&PID_8050' } | Select-Object -First 1
$path = '\\?\' + ($d.InstanceId -replace '\\','#').ToLower() + '#' + $guid
$out += "Device: $($d.InstanceId)"
$app = Get-Process -Name 'L-Connect 3' -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Path
if (-not $app) { $app = 'C:\Program Files\Lian-Li\L-Connect 3\L-Connect 3.exe' }
function Probe($label) { $r = [LedProbe]::Run($script:path); $script:out += "$label"; $script:out += $r; return ($r -notlike '*OPEN FAILED*') }
$freedBy = $null
$orgbWasRunning = [bool](Get-Process -Name OpenRGB -ErrorAction SilentlyContinue)
$lsWasRunning = (Get-Service -Name LightingService -ErrorAction SilentlyContinue).Status -eq 'Running'
try {
    $out += "OpenRGB processes: " + ((Get-Process -Name OpenRGB -ErrorAction SilentlyContinue | ForEach-Object { $_.Id }) -join ', ')
    $out += "Lighting-type processes: " + ((Get-Process | Where-Object { $_.ProcessName -match 'L-Connect|OpenRGB|Armoury|Aura|Lighting|Signal|iCUE|rgb' } | ForEach-Object { "$($_.ProcessName)($($_.Id))" }) -join ', ')
    if (Probe 'With everything running:') { $freedBy = 'nothing (it was free)' }
    if (-not $freedBy) {
        Get-Process -Name 'L-Connect 3' -ErrorAction SilentlyContinue | Stop-Process -Force
        Start-Sleep -Seconds 2
        if (Probe 'After closing the L-Connect app:') { $freedBy = 'L-Connect app' }
    }
    if (-not $freedBy) {
        Stop-Service -Name LConnectServiceWatcher -Force -ErrorAction SilentlyContinue
        Stop-Service -Name LConnectService -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 3
        if (Probe 'After also stopping the L-Connect service:') { $freedBy = 'L-Connect service' }
    } else {
        Stop-Service -Name LConnectServiceWatcher -Force -ErrorAction SilentlyContinue
        Stop-Service -Name LConnectService -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 3
    }
    if (-not $freedBy) {
        Get-Process -Name OpenRGB -ErrorAction SilentlyContinue | Stop-Process -Force
        Start-Sleep -Seconds 2
        if (Probe 'After also stopping OpenRGB:') { $freedBy = 'OpenRGB' }
    }
    if (-not $freedBy) {
        Stop-Service -Name LightingService -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 3
        $out += "LightingService: $((Get-Service LightingService -ErrorAction SilentlyContinue).Status)"
        if (Probe 'After also stopping Armoury Crate LightingService:') { $freedBy = 'LightingService' }
    }
    if (-not $freedBy) {
        $cand = Get-Process | Where-Object { $_.ProcessName -match 'Armoury|Aura|Asus|ROG|Signal|iCUE|Corsair|Lian|lighting|rgb' } | ForEach-Object { "$($_.ProcessName)($($_.Id))" }
        $out += "Still held. Other lighting-type processes running: " + ($cand -join ', ')
    }
    $out += "RESULT: strip released by stopping -> $freedBy"
} catch { $out += "ERROR: $_" }
finally {
    # L-Connect first, so it can claim the strip before anything else comes back
    Start-Service -Name LConnectService -ErrorAction SilentlyContinue
    Start-Service -Name LConnectServiceWatcher -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 25
    if ($lsWasRunning) { Start-Service -Name LightingService -ErrorAction SilentlyContinue }
    if ($orgbWasRunning) { Start-ScheduledTask -TaskPath '\ThemeSwitch\' -TaskName 'OpenRGB-Server' -ErrorAction SilentlyContinue }
    if (Test-Path $app) { Start-Process "$env:SystemRoot\explorer.exe" -ArgumentList "`"$app`"" }
    $theme = (Get-Content (Join-Path (Split-Path $PSScriptRoot) 'current-theme.txt') -ErrorAction SilentlyContinue | Select-Object -First 1)
    $names = @{ cyanred = 'Cyan Red'; purple = 'Purple'; cyan = 'Cyan'; bw = 'Black White' }
    $bat = Join-Path (Split-Path $PSScriptRoot) ("Theme - " + $names[$theme] + ".bat")
    Start-Sleep -Seconds 8
    if (Test-Path $bat) { Start-Process "$env:SystemRoot\explorer.exe" -ArgumentList "`"$bat`"" }   # re-apply theme (runs un-elevated)
    $out += "L-Connect, OpenRGB and LightingService started again; theme '$theme' re-applied."
    $out | Set-Content -Path $report -Encoding UTF8
}
