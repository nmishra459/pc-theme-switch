"""Tiny OpenRGB SDK client (stdlib only) for the theme switcher.

usage:
  py orgb.py list                 -> writes openrgb-report.json next to this file
  py orgb.py build                -> creates the 'Cyan Red', 'Purple', 'Cyan' profiles on the server
  py orgb.py apply <theme>        -> paints keyboard/RAM/motherboard for theme (cyanred|purple|cyan)
  py orgb.py save "<name>"        -> saves current state as a server profile
  py orgb.py load "<name>"        -> loads a server profile
Talks to the OpenRGB SDK server on 127.0.0.1:6742 (started elevated by the ThemeSwitch setup).
"""
import json, os, socket, struct, sys, time

HOST, PORT = '127.0.0.1', 6742
CLIENT_PROTO = 3          # v3 layout: modes have brightness fields, zones have no segments
HERE = os.path.dirname(os.path.abspath(__file__))

# Theme colors (r, g, b). Cyan Red keeps the current layout: cyan keyboard, red/cyan RAM.
CYAN_ACCENT = (38, 244, 255)   # the cyan L-Connect uses
RED = (255, 0, 0)
THEMES = {
    'purple':  {'keyboard': [(130, 60, 255)], 'ram': [(130, 60, 255)], 'board': [(130, 60, 255)]},
    'cyan':    {'keyboard': [(0, 210, 255)],  'ram': [(0, 210, 255)],  'board': [(0, 210, 255)]},
    'bw':      {'keyboard': [(255, 255, 255)], 'ram': [(255, 255, 255)], 'board': [(255, 255, 255)]},
    'off':     {'keyboard': [(0, 0, 0)], 'ram': [(0, 0, 0)], 'board': [(0, 0, 0)]},
    'cyanred': {'keyboard': [CYAN_ACCENT],    'ram': [RED] * 4 + [CYAN_ACCENT] * 4, 'board': [RED]},
}
PROFILE_NAMES = {'cyanred': 'Cyan Red', 'purple': 'Purple', 'cyan': 'Cyan', 'bw': 'Black White'}
SKIP_WORDS = ('stream deck', 'elgato')     # never touch the Stream Deck


class SDK:
    def __init__(self):
        self.s = socket.create_connection((HOST, PORT), timeout=10)
        self.send(40, 0, struct.pack('<I', CLIENT_PROTO))
        _, _, data = self.recv()
        self.proto = min(struct.unpack('<I', data)[0], CLIENT_PROTO)
        self.send(50, 0, b'ThemeSwitch\x00')

    def send(self, pkt, dev, data=b''):
        self.s.sendall(b'ORGB' + struct.pack('<III', dev, pkt, len(data)) + data)

    def _read(self, n):
        buf = b''
        while len(buf) < n:
            chunk = self.s.recv(n - len(buf))
            if not chunk:
                raise ConnectionError('server closed connection')
            buf += chunk
        return buf

    def recv(self):
        hdr = self._read(16)
        assert hdr[:4] == b'ORGB', hdr
        dev, pkt, size = struct.unpack('<III', hdr[4:])
        return dev, pkt, self._read(size)

    def recv_pkt(self, want):
        while True:            # skip unsolicited packets like DEVICE_LIST_UPDATED (100)
            dev, pkt, data = self.recv()
            if pkt == want:
                return data

    def count(self):
        self.send(0, 0)
        return struct.unpack('<I', self.recv_pkt(0))[0]

    def controller(self, i):
        self.send(1, i, struct.pack('<I', self.proto))
        return parse_controller(self.recv_pkt(1), self.proto)

    def custom_mode(self, i):
        self.send(1100, i)

    def update_leds(self, i, colors):
        body = struct.pack('<H', len(colors)) + b''.join(struct.pack('<BBBB', r, g, b, 0) for r, g, b in colors)
        self.send(1050, i, struct.pack('<I', 4 + len(body)) + body)

    def _mode_payload(self, idx, m):
        name = m['name'].encode() + b'\x00'
        b = struct.pack('<i', idx) + struct.pack('<H', len(name)) + name
        b += struct.pack('<iIII', m['value'], m['flags'], m['speed_min'], m['speed_max'])
        if self.proto >= 3: b += struct.pack('<II', m['brightness_min'], m['brightness_max'])
        b += struct.pack('<III', m['colors_min'], m['colors_max'], m['speed'])
        if self.proto >= 3: b += struct.pack('<I', m['brightness'])
        b += struct.pack('<II', m['direction'], m['color_mode'])
        b += struct.pack('<H', len(m['colors'])) + b''.join(struct.pack('<I', c) for c in m['colors'])
        return struct.pack('<I', 4 + len(b)) + b

    def update_mode(self, i, idx, m):
        self.send(1101, i, self._mode_payload(idx, m))      # RGBCONTROLLER_UPDATEMODE

    def save_mode(self, i, idx, m):
        self.send(1102, i, self._mode_payload(idx, m))      # RGBCONTROLLER_SAVEMODE (writes to the device)

    def save_profile(self, name):
        self.send(151, 0, name.encode() + b'\x00')

    def load_profile(self, name):
        self.send(152, 0, name.encode() + b'\x00')

    def profiles(self):
        self.send(150, 0)
        d = self.recv_pkt(150)
        n = struct.unpack_from('<H', d, 4)[0]
        off, out = 6, []
        for _ in range(n):
            ln = struct.unpack_from('<H', d, off)[0]; off += 2
            out.append(d[off:off + ln].rstrip(b'\x00').decode(errors='replace')); off += ln
        return out


def parse_controller(d, proto):
    off = 0
    def u16():
        nonlocal off; v = struct.unpack_from('<H', d, off)[0]; off += 2; return v
    def u32():
        nonlocal off; v = struct.unpack_from('<I', d, off)[0]; off += 4; return v
    def i32():
        nonlocal off; v = struct.unpack_from('<i', d, off)[0]; off += 4; return v
    def string():
        nonlocal off; n = u16(); v = d[off:off + n].rstrip(b'\x00').decode(errors='replace'); off += n; return v
    u32()  # data size
    c = {'type': i32(), 'name': string()}
    if proto >= 1: c['vendor'] = string()
    c['description'] = string(); c['version'] = string(); c['serial'] = string(); c['location'] = string()
    nmodes = u16(); c['active_mode'] = i32(); c['modes'] = []
    for _ in range(nmodes):
        m = {'name': string(), 'value': i32(), 'flags': u32(), 'speed_min': u32(), 'speed_max': u32()}
        if proto >= 3: m['brightness_min'] = u32(); m['brightness_max'] = u32()
        m['colors_min'] = u32(); m['colors_max'] = u32(); m['speed'] = u32()
        if proto >= 3: m['brightness'] = u32()
        m['direction'] = u32(); m['color_mode'] = u32()
        nc = u16(); m['colors'] = [u32() for _ in range(nc)]
        c['modes'].append(m['name']); c.setdefault('mode_data', []).append(m)
    nz = u16(); c['zones'] = []
    for _ in range(nz):
        z = {'name': string(), 'type': i32(), 'leds_min': u32(), 'leds_max': u32(), 'leds_count': u32()}
        if u16() > 0:        # matrix map: height, width, then height*width u32 entries
            h = u32(); w = u32(); off += 4 * h * w
        c['zones'].append(z)
    nl = u16(); c['leds'] = []
    for _ in range(nl):
        c['leds'].append(string()); u32()
    c['num_leds'] = nl
    try:
        ncol = u16(); c['colors'] = [tuple(d[off + 4 * k: off + 4 * k + 3]) for k in range(ncol)]
    except Exception:
        c['colors'] = []
    return c


def kind(c):
    n = (c['name'] + ' ' + c.get('description', '')).lower()
    if any(w in n for w in SKIP_WORDS): return None
    if c['type'] == 5 or 'keyboard' in n or 'azoth' in n: return 'keyboard'   # 5 = DEVICE_TYPE_KEYBOARD
    if c['type'] == 1 or 'dram' in n: return 'ram'                               # 1 = DEVICE_TYPE_DRAM
    if c['type'] == 0 or 'eagle' in n or 'motherboard' in n: return 'board'      # 0 = DEVICE_TYPE_MOTHERBOARD
    return None


def pattern(cols, n):
    if len(cols) == 1: return cols * n
    # stretch a short pattern (e.g. 4 red + 4 cyan) across n LEDs
    return [cols[min(len(cols) - 1, i * len(cols) // max(n, 1))] for i in range(n)]


def apply(sdk, theme, log, only=None):
    t = THEMES[theme]
    for i in range(sdk.count()):
        c = sdk.controller(i)
        k = kind(c)
        if only is not None and (k not in only.get(i, ())):
            continue
        if not k or c['num_leds'] == 0:
            log.append(f'skip  #{i} {c["name"]}'); continue
        cols = pattern(t[k], c['num_leds'])
        static = next((j for j, m in enumerate(c.get('mode_data', [])) if m['name'].lower() == 'static'), None)
        if k == 'ram' and static is not None:
            m = c['mode_data'][static]
            sdk.update_mode(i, static, m); time.sleep(0.1)
            sdk.update_leds(i, cols); time.sleep(0.2)
            sdk.save_mode(i, static, m); time.sleep(0.3)
            log.append(f'paint+save #{i} {c["name"]} (ram static, saved to device)')
            continue
        sdk.custom_mode(i)
        time.sleep(0.05)
        sdk.update_leds(i, cols)
        log.append(f'paint #{i} {c["name"]} ({k}, {c["num_leds"]} LEDs)')


THEMES_DIR = os.path.dirname(HERE)


def wanted_theme():
    cur = os.path.join(THEMES_DIR, 'current-theme.txt')
    theme = open(cur).read().strip() if os.path.exists(cur) else 'cyanred'
    if theme not in THEMES: theme = 'cyanred'
    if os.path.exists(os.path.join(THEMES_DIR, 'lights-off.flag')): theme = 'off'
    return theme


def mismatched(sdk, theme):
    """controllers whose LEDs don't show the theme right now -> {index: (kind,)}"""
    bad = {}
    t = THEMES[theme]
    for i in range(sdk.count()):
        c = sdk.controller(i)
        k = kind(c)
        if not k or c['num_leds'] == 0 or not c.get('colors'):
            continue
        want = pattern(t[k], c['num_leds'])
        have = c['colors'][:c['num_leds']]
        if k == 'ram':
            static = next((j for j, m in enumerate(c.get('mode_data', [])) if m['name'].lower() == 'static'), None)
            if static is not None and c['active_mode'] != static:
                bad[i] = (k,); continue
        if any(abs(a - b) > 8 for w, h in zip(want, have) for a, b in zip(w, h)):
            bad[i] = (k,)
    return bad


def start_watch():
    """make sure one background 'watch' process is running (it exits at once if one already is)"""
    import subprocess
    exe = sys.executable
    w = exe.replace('python.exe', 'pythonw.exe')
    if os.path.exists(w): exe = w
    subprocess.Popen([exe, os.path.abspath(__file__), 'watch'], creationflags=0x08000000 | 0x00000008,
                     close_fds=True)


def watch():
    """runs forever: every minute, repaint any RGB device that drifted off the theme (e.g. after sleep)"""
    import ctypes
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.CreateMutexW.restype = ctypes.c_void_p
    _mutex = k32.CreateMutexW(None, False, 'Local\\ThemeSwitchRGBWatch')
    if ctypes.get_last_error() == 183:      # already running
        return
    logf = os.path.join(HERE, 'orgb.log')
    def note(msg):
        with open(logf, 'a') as f: f.write(time.strftime('%Y-%m-%d %H:%M:%S') + '  watch: ' + msg + '\n')
    note('started')
    strikes = {}
    while True:
        time.sleep(60)
        try:
            sdk = SDK(); theme = wanted_theme()
            bad = mismatched(sdk, theme)
            if bad:
                # a device that never reads back right twice in a row after a repaint is left alone
                bad = {i: k for i, k in bad.items() if strikes.get(i, 0) < 3}
                if bad:
                    log = []
                    apply(sdk, theme, log, only=bad)
                    note(f'{theme}: repainted ' + '; '.join(log))
                    for i in bad: strikes[i] = strikes.get(i, 0) + 1
            else:
                strikes = {}
            sdk.s.close()
        except Exception as e:
            if 'refused' not in str(e).lower():
                note(f'check failed: {e}')


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'list'
    if cmd == 'watch':
        watch(); return
    log = []
    sdk, tries = None, (12 if cmd in ('apply-current', 'resume') else 1)
    for attempt in range(tries):
        try:
            sdk = SDK(); break
        except OSError as e:
            err = e
            if attempt < tries - 1: time.sleep(5)
    if sdk is None:
        e = err
        print(f'Could not reach the OpenRGB server on {HOST}:{PORT} ({e}). Is the ThemeSwitch setup done?')
        sys.exit(2)
    log.append(f'protocol {sdk.proto}')
    if cmd == 'list':
        ctrls = [sdk.controller(i) for i in range(sdk.count())]
        rep = {'protocol': sdk.proto, 'profiles': sdk.profiles(),
               'controllers': [{k: c[k] for k in ('name', 'type', 'location', 'modes', 'zones', 'num_leds')} | {'kind': kind(c)} for c in ctrls]}
        json.dump(rep, open(os.path.join(HERE, 'openrgb-report.json'), 'w'), indent=2)
        log.append(f'{len(ctrls)} controllers written to openrgb-report.json')
    elif cmd == 'build':
        for th in ('purple', 'cyan', 'cyanred'):      # end on Cyan Red = current look
            apply(sdk, th, log); time.sleep(0.5)
            sdk.save_profile(PROFILE_NAMES[th]); time.sleep(0.5)
            log.append(f'saved profile {PROFILE_NAMES[th]}')
        log.append('profiles now: ' + ', '.join(sdk.profiles()))
    elif cmd == 'apply':
        apply(sdk, sys.argv[2], log)
        start_watch()
    elif cmd == 'resume':             # used after sleep/wake: re-apply the current theme, then once more later
        start_watch()
        cur = os.path.join(os.path.dirname(HERE), 'current-theme.txt')
        theme = open(cur).read().strip() if os.path.exists(cur) else 'cyanred'
        if theme not in THEMES: theme = 'cyanred'
        if os.path.exists(os.path.join(os.path.dirname(HERE), 'lights-off.flag')): theme = 'off'   # lights key is off
        for wait in (0, 45):
            time.sleep(wait)
            try:
                apply(sdk, theme, log)
            except Exception as e:
                log.append(f'apply failed: {e}')
                try: sdk = SDK(); apply(sdk, theme, log)
                except Exception as e2: log.append(f'retry failed: {e2}')
    elif cmd == 'apply-current':      # used at logon: re-apply whatever theme was last chosen
        cur = os.path.join(os.path.dirname(HERE), 'current-theme.txt')
        theme = open(cur).read().strip() if os.path.exists(cur) else 'cyanred'
        if theme not in THEMES: theme = 'cyanred'
        try: os.remove(os.path.join(os.path.dirname(HERE), 'lights-off.flag'))   # lights always come back on at logon
        except OSError: pass
        apply(sdk, theme, log)
        start_watch()
        # also make sure L-Connect got the 8.8" screen's LED strip this boot (fixes it if not)
        guard = os.path.join(os.path.dirname(HERE), 'LConnect', 'led_guard.py')
        if os.path.exists(guard):
            import subprocess
            subprocess.Popen([sys.executable, guard], creationflags=0x08000000 | 0x00000008)
            log.append('started led_guard')
    elif cmd == 'save':
        sdk.save_profile(sys.argv[2]); log.append('saved ' + sys.argv[2])
    elif cmd == 'load':
        sdk.load_profile(sys.argv[2]); log.append('loaded ' + sys.argv[2])
    out = '\n'.join(log)
    print(out)
    with open(os.path.join(HERE, 'orgb.log'), 'a') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S') + f'  {cmd}\n' + out + '\n\n')


if __name__ == '__main__':
    main()
