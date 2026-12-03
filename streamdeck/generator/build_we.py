"""Build themed Wallpaper Engine projects (black hole + spaceman) into /mnt/user-data/outputs/we/<folder>."""
import sys, io, os, json, shutil, collections, subprocess
sys.path.insert(0, '/home/claude/tools')
from PIL import Image
from tex import parse, write
from themed import blackhole, spaceman_bg, spaceman_ch, colorn, THEMES
from theme import LABEL

OUT = '/mnt/user-data/outputs/we'

def load(f): return json.load(open(f, encoding='utf-8-sig'), object_pairs_hook=collections.OrderedDict)
def save(f, j): open(f, 'w', encoding='utf-8').write(json.dumps(j, indent='\t', ensure_ascii=False))
def light(theme, which, k):
    r, g, b = THEMES[theme]['rgb_' + which]
    return f'{(r + (255 - r) * k) / 255:.5f} {(g + (255 - g) * k) / 255:.5f} {(b + (255 - b) * k) / 255:.5f}'
def scaled(theme, which, k):
    r, g, b = THEMES[theme]['rgb_' + which]
    return f'{r / 255 * k:.5f} {g / 255 * k:.5f} {b / 255 * k:.5f}'

def recolor_tex(path, fn, fmt):
    t = parse(path)
    for m in t['images'][0]:
        im = Image.open(io.BytesIO(m['data'])); b = io.BytesIO()
        out = fn(im)
        if fmt == 'JPEG': out.convert('RGB').save(b, 'JPEG', quality=95)
        else: out.save(b, 'PNG', optimize=True)
        m['data'] = b.getvalue()
    write(t, path)
    return out

def project_json(src, dst, title, preview_img, scheme_rgb):
    j = load(src)
    j['title'] = title; j['preview'] = 'preview.jpg'
    for k in ('workshopid', 'workshopurl', 'approved'): j.pop(k, None)
    j['visibility'] = 'private'
    r, g, b = scheme_rgb
    j['general']['properties']['schemecolor']['value'] = f'{r/255:.5f} {g/255:.5f} {b/255:.5f}'
    save(dst + '/project.json', j)
    preview_img.save(dst + '/preview.jpg', quality=90)

def pack(src, dst_pkg, magic):
    subprocess.run([sys.executable, '-I', '/home/claude/tools/pkg.py', 'p', src, dst_pkg, magic], check=True)

def build_blackhole(theme):
    work = f'/home/claude/themes/bh_{theme}'; shutil.rmtree(work, ignore_errors=True)
    shutil.copytree('/home/claude/work/orig', work)
    last = recolor_tex(work + '/materials/Blackholemain2.tex', lambda im: blackhole(im, theme), 'JPEG')
    s = load(work + '/scene.json')
    for o in s['objects']:
        io_ = o.get('instanceoverride')
        if o['id'] == 582: io_['colorn'] = scaled(theme, 'cool', 0.55)   # fog
        if o['id'] == 646: io_['colorn'] = colorn(theme, 'warm')         # shooting star
        if o['id'] == 789: io_['colorn'] = colorn(theme, 'cool')         # shooting star
        if o['id'] == 612: io_['colorn'] = light(theme, 'cool', 0.4)     # explosion pulse
    save(work + '/scene.json', s)
    ss = load(work + '/particles/presets/shootingstar.json')
    for i in ss['initializer']:
        if i['name'] == 'colorrandom': i['max'] = '255 255 255'
    save(work + '/particles/presets/shootingstar.json', ss)
    dst = f'{OUT}/blackhole_{theme}'; shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
    pack(work, dst + '/scene.pkg', 'PKGV0023')
    t = parse(work + '/materials/Blackholemain2.tex')
    prev = Image.open(io.BytesIO(t['images'][0][0]['data'])).convert('RGB').resize((640, 360))
    project_json('/mnt/user-data/uploads/431960/2981249186/project.json', dst,
                 f'4K SCI-FI Black Hole ({LABEL[theme]})', prev, THEMES[theme]['rgb_cool'])
    return dst

def build_spaceman(theme):
    work = f'/home/claude/themes/sm_{theme}'; shutil.rmtree(work, ignore_errors=True)
    shutil.copytree('/home/claude/work2/orig', work)
    recolor_tex(work + '/materials/bg.tex', lambda im: spaceman_bg(im, theme), 'JPEG')
    recolor_tex(work + '/materials/character.tex', lambda im: spaceman_ch(im, theme), 'PNG')
    s = load(work + '/scene.json')
    s['general']['clearcolor'] = '0.03000 0.03000 0.03000'
    cols = {18: colorn(theme, 'cool'), 32: colorn(theme, 'cool'), 41: colorn(theme, 'warm')}
    for o in s['objects']:
        if o['id'] in cols: o['instanceoverride']['colorn'] = cols[o['id']]
    save(work + '/scene.json', s)
    for f in ('particles/presets/ember.json', 'particles/presets/emberglow.json'):
        j = load(work + '/' + f)
        for i in j['initializer']:
            if i['name'] == 'colorrandom': i['min'] = i['max'] = '255 255 255'
        save(work + '/' + f, j)
    dst = f'{OUT}/spaceman_{theme}'; shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
    pack(work, dst + '/scene.pkg', 'PKGV0012')
    b = Image.open(io.BytesIO(parse(work + '/materials/bg.tex')['images'][0][1]['data'])).convert('RGBA')
    c = Image.open(io.BytesIO(parse(work + '/materials/character.tex')['images'][0][1]['data'])).convert('RGBA')
    b.alpha_composite(c); b = b.convert('RGB')
    project_json('/mnt/user-data/uploads/431960/2433382602/project.json', dst,
                 f'[Let Go] Spaceman Triple Monitor ({LABEL[theme]})', b.crop((1200, 0, 2640, 720)).resize((960, 480)), THEMES[theme]['rgb_cool'])
    b.resize((1920, 360)).save(f'/home/claude/themes/prev/spaceman_{theme}_full.jpg', quality=90)
    return dst

if __name__ == '__main__':
    for th in sys.argv[1:]:
        print(build_blackhole(th)); print(build_spaceman(th))
