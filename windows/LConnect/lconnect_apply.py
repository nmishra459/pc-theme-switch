"""Push a saved L-Connect lighting preset to the wireless fans/Strimers.

L-Connect's service only re-sends the "merged" lighting group on restart; every
other wireless device keeps whatever colour it last received.  This script reads
the preset's lighting snapshot and sends each fan group / Strimer its colours via
the service's local HTTP API (127.0.0.1:11021) - the same calls the app makes.

usage: py -3 lconnect_apply.py "<Presets\\Name>" [theme-tag]
"""
import base64, glob, gzip, json, os, sys, time, urllib.parse, urllib.request

PORT = 11021
WIRELESS_TYPES = {16973824, 16973826}
SCREEN_TYPES = {17043456, 17043457}
AIO_TYPES = {17104896, 17104897}
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'lconnect_apply.log')
TAG = sys.argv[2] if len(sys.argv) > 2 else ''
OFF = '--off' in sys.argv          # lights key: same layout, every colour black


def log(msg):
    line = time.strftime('%Y-%m-%dT%H:%M:%S') + f'  [{TAG}] {msg}'
    print(line)
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except OSError:
        pass


def post(query, body=None, timeout=10):
    url = f'http://127.0.0.1:{PORT}/?' + urllib.parse.urlencode(query)
    data = (json.dumps(body) if body is not None else '').encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode('utf-8', 'replace')
    return json.loads(raw) if raw else None


def load(path):
    b = open(path, 'rb').read()
    try:
        b = gzip.decompress(b)
    except OSError:
        pass
    return json.loads(b.decode('utf-8-sig'))


def argb(colors, black=False):
    if black:
        return [{'A': 255, 'R': 0, 'G': 0, 'B': 0} for c in colors or []]
    return [{'A': c.get('A', 255), 'R': c['R'], 'G': c['G'], 'B': c['B']} for c in colors or []]


def wait_for_preset_apply(start, timeout=75):
    """Wait until Apply-LConnectPreset (run by the elevated task) has finished."""
    alog = os.path.join(os.path.dirname(HERE), 'Presets', 'Apply-LConnectPreset.log')
    end = time.time() + timeout
    while time.time() < end:
        try:
            if os.path.getmtime(alog) >= start - 1:
                last = open(alog, encoding='utf-8', errors='replace').read().strip().splitlines()[-1]
                if 'restarted' in last or 'skipping' in last or 'ERROR' in last.upper():
                    return last
        except (OSError, IndexError):
            pass
        time.sleep(1)
    return None


def wait_for_controller(timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        try:
            if post({'action': 'Ping'}, timeout=3) == 'OK':
                ctrls = post({'action': 'SyncControllerList'}, timeout=5) or {}
                for path, typ in ctrls.items():
                    if typ in WIRELESS_TYPES:
                        dp = base64.b64encode(path.encode('utf-8')).decode()
                        # returns a bool once the RF controller is initialised
                        if post({'action': 'Device', 'devicePath': dp, 'type': 'IsDevicesLocked'}, timeout=5) is not None:
                            return dp
        except Exception:
            pass
        time.sleep(2)
    return None


def main():
    preset = sys.argv[1]
    lc = os.path.join(preset, 'L-Connect') if os.path.isdir(os.path.join(preset, 'L-Connect')) else preset
    start = float(os.environ.get('THEME_SWITCH_START', time.time()))

    lighting, merge = None, None
    for f in glob.glob(os.path.join(lc, 'device', '*', '*')):
        try:
            d = load(f)
        except Exception:
            continue
        if d.get('DeviceID') == 'LWireless-Controller' and d.get('Type') == 'Lighting':
            lighting = d['Data']
        elif d.get('DeviceID') == 'MergeLightingEffectSetting':
            merge = d['Data']
    if not lighting:
        log(f'No wireless lighting snapshot in {lc} - nothing to do')
        return 0

    skip = set()
    if merge and merge.get('NeedApply'):
        skip = {x['MacStr'] for x in merge.get('DeviceList') or []}

    if '--no-wait' not in sys.argv:
        last = wait_for_preset_apply(start)
        log(f'L-Connect preset step: {last or "no log line seen (continuing)"}')
        time.sleep(3)
    dp = wait_for_controller()
    if not dp:
        log('ERROR: L-Connect service / wireless controller not reachable')
        return 1

    ok = 0
    for mac, e in (lighting.get('FanLighting') or {}).items():
        if mac in skip:
            continue
        cfg = {
            'MacStr': mac, 'FanCount': e.get('FanNum', 0),
            'SLV3Mode': e.get('Slv3Effect', 4), 'SLV4Mode': e.get('Slv4Effect', 1),
            'TLV2Mode': e.get('TLEffect', 4), 'SLINFWMode': e.get('SLINFEffect', 0),
            'CLMode': e.get('CLEffect', 1), 'H2Mode': e.get('H2Effect', 1),
            'LC217Mode': e.get('EvogEffect', 0), 'P28Mode': e.get('P28Effect', 0),
            'UpDownSwap': bool(e.get('isFlip', False)), 'MergeMode': e.get('UIEffect', 4),
            'Scope': e.get('EffectScope', 2), 'Speed': e.get('SpeedType', 5),
            'Direction': e.get('iDir', 0), 'Brightness': e.get('BrightnessType', 128),
            'Color': argb(e.get('UserColors')), 'LedNum': e.get('ledNum', 0),
        }
        if OFF:
            cfg['Brightness'] = 0          # black colours make the fans fall back to their default RGB
        for attempt in range(3):
            try:
                r = post({'action': 'Device', 'devicePath': dp, 'type': 'FanLightingSetting'}, cfg, timeout=15)
                if r is True:
                    break
            except Exception as ex:
                r = ex
            time.sleep(1.5)
        log(f'fans {mac}: {[(c["R"], c["G"], c["B"]) for c in cfg["Color"]]} bri {cfg["Brightness"]} -> {r}')
        ok += r is True
        time.sleep(0.05)

    for mac, segs in (lighting.get('StrimerSingleLighting') or {}).items():
        if mac in skip or not segs or len(segs) < 6:
            continue
        arr = []
        for s in segs:
            s = dict(s)
            s['UserColors'] = argb(s.get('UserColors'))
            if OFF:
                s['BrightnessType'] = 0
            arr.append(s)
        try:
            post({'action': 'Device', 'devicePath': dp, 'type': 'StrSingleLightSetting'},
                 {'MacStr': mac, 'LightEffectSetArray': arr}, timeout=15)
            r = 'sent'
            ok += 1
        except Exception as ex:
            r = ex
        log(f'strimer {mac}: {(arr[0]["UserColors"] or [{}])[0]} -> {r}')
        time.sleep(0.05)

    if merge and merge.get('NeedApply') and merge.get('DeviceList'):
        les = merge.get('LightingEffectSetting') or {}
        cfg = {
            'PortOrderList': [x['MacStr'] for x in merge['DeviceList']],
            'DirectionList': [x.get('Direction', 0) for x in merge['DeviceList']],
            'MergeMode': les.get('UIEffect', 3), 'Scope': les.get('EffectScope', 2),
            'Speed': les.get('SpeedType', 5), 'Direction': les.get('iDir', 0),
            'Brightness': les.get('BrightnessType', 64), 'Color': argb(les.get('UserColors')),
        }
        if OFF:
            cfg['Brightness'] = 0
        try:
            r = post({'action': 'SetWMergeLightingEffect'}, cfg, timeout=20)
        except Exception as ex:
            r = ex
        log(f'merged group {cfg["PortOrderList"]}: {[(c["R"], c["G"], c["B"]) for c in cfg["Color"]]} -> {r}')
        ok += r is True

    # Both screens (8.8" + AIO OLED): switch the panels off for the lights key, back on otherwise
    try:
        ctrls = post({'action': 'SyncControllerList'}, timeout=5) or {}
    except Exception:
        ctrls = {}
    for path, typ in ctrls.items():
        if typ not in SCREEN_TYPES | AIO_TYPES:
            continue
        sdp = base64.b64encode(path.encode('utf-8')).decode()
        name = '8.8in' if typ in SCREEN_TYPES else 'AIO'
        res = []
        for typ2, body in (('GetIsScreenOn', None), ('SetIsScreenOn', not OFF), ('GetIsScreenOn', None)):
            try:
                res.append(post({'action': 'Device', 'devicePath': sdp, 'type': typ2}, body, timeout=15))
            except Exception as ex:
                res.append(f'ERR {ex}')
        log(f'{name} screen on={not OFF}: {res}')
        if name == '8.8in':
            info = []
            for t3 in ('GetBrightness', 'GetLightingEffectSetting', 'GetLightingEffectSettings'):
                try:
                    info.append((t3, post({'action': 'Device', 'devicePath': sdp, 'type': t3}, None, timeout=10)))
                except Exception as ex:
                    info.append((t3, f'ERR {ex}'))
            log(f'8.8in info: {info}')

    # 8.8" Universal Screen: point its custom background at this theme's image, live
    img = None
    for f in glob.glob(os.path.join(lc, 'profile', '*')):
        try:
            d = load(f)
        except Exception:
            continue
        if isinstance(d, dict) and 'LandscapeTemplateConfig' in d:
            side = 'LandscapeTemplateConfig' if d.get('IsLandscape', True) else 'PortraitTemplateConfig'
            ct = (d.get(side) or {}).get('CustomTheme') or {}
            img = ct.get('AppliedImageVideoPath') or ct.get('SelectedImageVideoPath')
    # per-theme screen choices (screens.json next to this script) override the preset
    extra = {}
    try:
        extra = json.load(open(os.path.join(HERE, 'screens.json'), encoding='utf-8')).get(TAG, {})
    except Exception:
        pass
    img = extra.get('screen88') or img
    if OFF:
        # the 8.8" can't switch its panel off, so show a black picture instead; leave the AIO template alone
        img, extra = os.path.join(os.path.dirname(HERE), '8.8in Black.jpg'), {}
    if img:
        try:
            ctrls = post({'action': 'SyncControllerList'}, timeout=5) or {}
        except Exception:
            ctrls = {}
        screens = [p for p, t in ctrls.items() if t in SCREEN_TYPES]
        for path in screens:
            sdp = base64.b64encode(path.encode('utf-8')).decode()
            res = []
            for typ, body in (('SetCustomThemeImageVideoFilePath', img),
                              ('ApplyBackgroundOnlyCustomTheme', None),
                              ('SaveProfile', None)):
                try:
                    r = post({'action': 'Device', 'devicePath': sdp, 'type': typ}, body, timeout=30)
                    res.append(r.get('Success') if isinstance(r, dict) else r)
                except Exception as ex:
                    res.append(str(ex))
            log(f'8.8in screen -> {os.path.basename(img)}: {res}')
            ok += 1
        if not screens:
            log('8.8in screen not found in controller list')

    # AIO curved OLED: apply this theme's saved full-screen template
    tpl = extra.get('aio_template')
    if tpl:
        try:
            ctrls = post({'action': 'SyncControllerList'}, timeout=5) or {}
        except Exception:
            ctrls = {}
        aios = [p for p, t in ctrls.items() if t in AIO_TYPES]
        for path in aios:
            adp = base64.b64encode(path.encode('utf-8')).decode()
            res = []
            for typ, body in (('Apply2DTemplate', tpl), ('SaveProfile', None)):
                try:
                    r = post({'action': 'Device', 'devicePath': adp, 'type': typ}, body, timeout=30)
                    res.append(r.get('Success') if isinstance(r, dict) else r)
                except Exception as ex:
                    res.append(str(ex))
            log(f'AIO screen -> template {tpl[:17]}: {res}')
            ok += 1
        if not aios:
            log('AIO screen not found in controller list')

    log(f'done ({ok} updates sent)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
