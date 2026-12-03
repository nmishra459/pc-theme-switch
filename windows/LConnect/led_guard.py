"""Keeps the 8.8" screen's LED edge strip working without anyone having to step in.

A stray OpenRGB instance (not the ThemeSwitch one) can grab the strip's USB connection
before L-Connect does; the strip then falls back to rainbow. This script:
  1. records where every OpenRGB process comes from (OpenRGB-lookup.txt, once),
  2. stops OpenRGB through its scheduled task (at most once every 3 hours),
  3. checks L-Connect's own log: if L-Connect's last start found no LED strip, restarts
     L-Connect through the existing \\ThemeSwitch task (no admin prompt) and re-applies
     the current theme's lights.
Run with no arguments. Logs to led_guard.log next to this file.
"""
import glob, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES_DIR = os.path.dirname(HERE)
LOG = os.path.join(HERE, 'led_guard.log')
LC_LOGS = r'C:\ProgramData\Lian-Li\L-Connect 3\logs'
PRESETS = {'cyanred': 'Cyan Red', 'purple': 'Purple', 'cyan': 'Cyan', 'bw': 'Black White'}
NOWIN = 0x08000000  # CREATE_NO_WINDOW


def log(msg):
    line = time.strftime('%Y-%m-%dT%H:%M:%S') + '  ' + msg
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except OSError:
        pass


def run(args, timeout=60):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout, creationflags=NOWIN)
    except Exception as e:
        log(f'run failed {args[0]}: {e}')
        return None


def strip_status():
    """Return True/False for whether L-Connect's most recent start found the LED strip, None if unknown."""
    files = sorted(glob.glob(os.path.join(LC_LOGS, 'L-Connect-Service-*.log')), key=os.path.getmtime)
    for path in reversed(files[-2:]):
        try:
            lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
        except OSError:
            continue
        found = None
        for line in lines:
            if 'Service starting' in line:
                found = None
            elif 'Led88Devs has been updated' in line:
                try:
                    found = bool(json.loads(line).get('devices'))
                except Exception:
                    found = '[]' not in line
        if found is not None:
            return found
    return None


def current_theme():
    try:
        t = open(os.path.join(THEMES_DIR, 'current-theme.txt')).read().strip()
        return t if t in PRESETS else 'cyanred'
    except OSError:
        return 'cyanred'


def main():
    # 1. one-time lookup of where OpenRGB processes come from
    if not os.path.exists(os.path.join(THEMES_DIR, 'OpenRGB-lookup.txt')):
        run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(HERE, 'find_openrgb.ps1')])

    ok = strip_status()
    if ok is not False:
        log(f'strip status {ok} - nothing to do')
        return 0

    # never repair more than once every 3 hours (a repair briefly restores L-Connect's saved preset)
    stamp = os.path.join(HERE, 'led_guard.last')
    try:
        if time.time() - os.path.getmtime(stamp) < 3 * 3600:
            log('strip not claimed, but a repair ran recently - leaving it')
            return 0
    except OSError:
        pass
    open(stamp, 'w').write(time.strftime('%Y-%m-%dT%H:%M:%S'))

    # 2. stop OpenRGB through its own task (it runs as admin, so it can't be closed directly)
    r = run(['schtasks', '/end', '/tn', '\\ThemeSwitch\\OpenRGB-Server'])
    log('strip not claimed by L-Connect; stopping OpenRGB task: ' + ((r.stdout + r.stderr).strip() if r else '?'))
    time.sleep(3)

    # 3. restart L-Connect via the existing elevated task, then re-apply the theme's lights
    theme = current_theme()
    task = f'\\ThemeSwitch\\LConnect-{theme}'
    if run(['schtasks', '/query', '/tn', task]).returncode != 0:
        task = '\\ThemeSwitch\\LConnect-cyanred'
    start = time.time()
    run(['schtasks', '/run', '/tn', task])
    log(f'restarting L-Connect via {task}')
    apply_log = os.path.join(THEMES_DIR, 'Presets', 'Apply-LConnectPreset.log')
    while time.time() - start < 90:
        time.sleep(2)
        try:
            if os.path.getmtime(apply_log) >= start and 'restarted' in open(apply_log, encoding='utf-8', errors='replace').read().splitlines()[-1]:
                break
        except (OSError, IndexError):
            pass
    time.sleep(12)
    log(f'after restart: strip found = {strip_status()}')
    run(['schtasks', '/run', '/tn', '\\ThemeSwitch\\OpenRGB-Server'])
    time.sleep(15)
    run([sys.executable, os.path.join(THEMES_DIR, 'OpenRGB', 'orgb.py'), 'apply', theme], timeout=90)
    log('OpenRGB started again and keyboard/RAM colours re-applied')
    py = sys.executable
    run([py, os.path.join(HERE, 'lconnect_apply.py'), os.path.join(THEMES_DIR, 'Presets', PRESETS[theme]), theme], timeout=120)
    log(f're-applied {theme} lights')
    return 0


if __name__ == '__main__':
    sys.exit(main())
