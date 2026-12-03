"""Animated (GIF) Stream Deck keys: a different subtle loop per icon, in each theme's colours."""
import os, sys, math
sys.path.insert(0, '/home/claude/tools')
import numpy as np
from PIL import Image, ImageChops
import sdicons as S
import sdtheme as T
from sdtheme import colors

U = S.U
N = 36            # frames per loop
MS = 50           # ms per frame -> 1.8 s loop
TAU = 2 * math.pi

# ---------- frame helpers ----------
def on_black(im):
    k = Image.new('RGBA', (S.S, S.S), (0, 0, 0, 255)); k.alpha_composite(im); return k.convert('RGB')

def xform(im, dx=0, dy=0, rot=0, scale=1.0):
    w = S.S
    if scale != 1.0:
        n = int(round(w * scale)); r = im.resize((n, n), Image.BICUBIC)
        c = Image.new('RGBA', (w, w), (0, 0, 0, 0)); c.alpha_composite(r, ((w - n) // 2, (w - n) // 2)) if n <= w else c.alpha_composite(r.crop(((n - w) // 2, (n - w) // 2, (n - w) // 2 + w, (n - w) // 2 + w)))
        im = c
    if rot: im = im.rotate(rot, Image.BICUBIC)
    if dx or dy:
        c = Image.new('RGBA', (w, w), (0, 0, 0, 0)); c.paste(im, (int(round(dx)), int(round(dy))), im); im = c
    return im

def bright(im, k):
    a = np.asarray(im).astype(np.float32); a[..., 3] *= k; return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

def shine(im, t):
    """diagonal highlight band sweeping across the glyph once per loop (idle most of the time)"""
    a = np.asarray(im).astype(np.float32)
    y, x = np.mgrid[0:S.S, 0:S.S]
    pos = (t * 2.2 - 0.6) * S.S * 2           # sweep in first ~half of loop
    band = np.exp(-(((x + y) - pos) / 14.0) ** 2) * 0.75
    a[..., :3] = a[..., :3] + (255 - a[..., :3]) * band[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

def save_gif(frames, path, ms=MS):
    fr = [on_black(f) for f in frames]
    pal = [f.quantize(colors=255, method=Image.MEDIANCUT, dither=Image.Dither.NONE) for f in fr]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=ms, loop=0, optimize=False, disposal=1)

# ---------- parametric glyphs ----------
def sparkle(d, cx, cy, r, thin=0.18, rot=0.0):
    pts = []
    for i in range(8):
        a = -math.pi / 2 + rot + i * math.pi / 4
        rr = r if i % 2 == 0 else r * thin
        pts.append((U(cx + rr * math.cos(a)), U(cy + rr * math.sin(a))))
    d.polygon(pts, fill=255)

def genshin(t):          # big star breathes, small stars twinkle out of phase
    im, d = S.canvas()
    sparkle(d, 72, 72, 40 * (1 + 0.05 * math.sin(TAU * t)))
    sparkle(d, 110, 34, 11 * (0.55 + 0.45 * (0.5 + 0.5 * math.sin(TAU * t + 2.1))))
    sparkle(d, 36, 108, 8 * (0.55 + 0.45 * (0.5 + 0.5 * math.sin(TAU * t + 4.2))))
    return S.finish(im)

def starrail(t):         # sleepers stream toward you, star gently twinkles
    im, d = S.canvas()
    d.polygon([(U(22), U(126)), (U(33), U(126)), (U(68), U(62)), (U(65), U(62))], fill=255)
    d.polygon([(U(111), U(126)), (U(122), U(126)), (U(79), U(62)), (U(76), U(62))], fill=255)
    for i in range(4):
        s = ((i + t) / 4) ** 1.6                   # 0 at horizon -> 1 at bottom
        y = 62 + s * 62; half = 6 + s * 46; th = 0.8 + s * 2.4
        d.rectangle([U(72 - half), U(y - th), U(72 + half), U(y + th)], fill=255)
    sparkle(d, 72, 34, 21 * (1 + 0.07 * math.sin(TAU * t)), rot=0.08 * math.sin(TAU * t))
    return S.finish(im)

def zzz(t):              # the three Zs bob one after another
    im, d = S.canvas()
    def z(x, y, s, w):
        d.polygon([(U(x), U(y)), (U(x + s), U(y)), (U(x + s), U(y + w)), (U(x + w * 1.6), U(y + s - w)),
                   (U(x + s), U(y + s - w)), (U(x + s), U(y + s)), (U(x), U(y + s)), (U(x), U(y + s - w)),
                   (U(x + s - w * 1.6), U(y + w)), (U(x), U(y + w))], fill=255)
    for i, (x, y, s, w) in enumerate([(20, 66, 52, 11), (78, 46, 36, 8), (108, 26, 24, 6)]):
        z(x, y - 5 * max(0, math.sin(TAU * t - i * 0.9)), s, w)
    return S.finish(im)

def moon(t):             # stars twinkle in turn
    im, d = S.canvas()
    d.ellipse([U(38), U(34), U(110), U(106)], fill=255)
    d.ellipse([U(58), U(22), U(124), U(88)], fill=0)
    for i, (x, y, r) in enumerate([(100, 50, 4.5), (112, 74, 3.2), (86, 38, 2.6)]):
        k = 0.35 + 0.65 * (0.5 + 0.5 * math.cos(TAU * t - i * TAU / 3))
        r *= k
        d.ellipse([U(x - r), U(y - r), U(x + r), U(y + r)], fill=255)
    return S.finish(im)

def broadcast(t, live=True):   # arcs light up outward like a signal
    im, d = S.canvas()
    cx = cy = 72
    d.ellipse([U(cx - 11), U(cy - 11), U(cx + 11), U(cy + 11)], fill=255)
    for i, r in enumerate((26, 42)):
        ph = (t - i * 0.18) % 1
        v = 0.3 + 0.7 * math.exp(-((ph - 0.25) / 0.14) ** 2) if live else 1
        c = int(255 * v)
        d.arc([U(cx - r), U(cy - r), U(cx + r), U(cy + r)], -45, 45, fill=c, width=U(7))
        d.arc([U(cx - r), U(cy - r), U(cx + r), U(cy + r)], 135, 225, fill=c, width=U(7))
    return S.finish(im)

# ---------- per-key animations ----------
def build(theme, out, prefix, theme_key_png):
    os.makedirs(out, exist_ok=True)
    cool, warm, alt = colors(theme)
    static, _ = T.build(theme, '/tmp/static_' + theme, prefix)
    ts = [i / N for i in range(N)]
    sin = lambda t, p=0: math.sin(TAU * t + p)
    anims = {
        'GENSHIN': [S.colorize(genshin(t), cool) for t in ts],
        'HSR': [S.colorize(starrail(t), warm) for t in ts],
        'ZZZ': [S.colorize(zzz(t), cool) for t in ts],
        'SLEEP': [xform(S.colorize(moon(t), cool), dy=2 * sin(t)) for t in ts],
        'OBSSTREAM0': [S.colorize(broadcast(t), cool) for t in ts],
        'OBSSTREAM1': [S.colorize(broadcast(t), alt) for t in ts],
        'REC': [bright(static['REC'], 0.72 + 0.28 * (0.5 + 0.5 * sin(t))) for t in ts],          # breathing
        'POWER': [shine(static['POWER'], t) for t in ts],                                          # light sweep
        'OBS': [xform(static['OBS'], rot=-t * 120) for t in ts],                                   # slow spin (logo is 3-fold symmetric)
        'TWITCH': [xform(static['TWITCH'], dy=3 * sin(t)) for t in ts],                            # float
        'CLOSE': [xform(static['CLOSE'], rot=4 * sin(t)) for t in ts],                             # wobble
        'WAVE0': [xform(static['WAVE0'], scale=1 + 0.035 * abs(sin(t * 2))) for t in ts],          # voice pulse
        'WAVE1': [bright(static['WAVE1'], 0.8 + 0.2 * (0.5 + 0.5 * sin(t))) for t in ts],
        'AUDIO0': [xform(static['AUDIO0'], rot=3 * sin(t)) for t in ts],                           # headphones sway
        'AUDIO1': [xform(static['AUDIO1'], scale=1 + 0.03 * max(0, sin(t * 2))) for t in ts],      # speaker thump
        'THEME': [shine(Image.open(theme_key_png).convert('RGBA'), (t + 0.5) % 1) for t in ts],
    }
    names = {}
    for k, fr in anims.items():
        n = f'THEME_{theme.upper()}.gif' if k == 'THEME' else f'{prefix}_{k}.gif'
        save_gif(fr, os.path.join(out, n), ms=110 if k == 'OBS' else MS); names[k] = n
    return anims, names

def bulb(t):             # rays light up around the bulb one after another
    im, d = S.canvas()
    d.ellipse([U(46), U(26), U(98), U(78)], fill=255)
    d.polygon([(U(54), U(68)), (U(90), U(68)), (U(84), U(92)), (U(60), U(92))], fill=255)
    d.ellipse([U(56), U(36), U(88), U(68)], fill=0)                  # hollow glass
    d.line([U(66), U(66), U(72), U(56), U(78), U(66)], fill=255, width=U(4))   # filament
    for y in (98, 106):
        d.rounded_rectangle([U(60), U(y - 2.5), U(84), U(y + 2.5)], radius=U(2), fill=255)
    d.rounded_rectangle([U(65), U(110), U(79), U(116)], radius=U(3), fill=255)
    rays = [-150, -120, -90, -60, -30]
    for i, a in enumerate(rays):
        ph = (t - i / len(rays)) % 1
        v = 0.25 + 0.75 * math.exp(-((ph - 0.15) / 0.12) ** 2)
        r0, r1 = 34, 44 + 4 * v
        a = math.radians(a)
        d.line([U(72 + r0 * math.cos(a)), U(52 + r0 * math.sin(a)), U(72 + r1 * math.cos(a)), U(52 + r1 * math.sin(a))],
               fill=int(255 * v), width=U(5))
    return S.finish(im)

def wallpaper(t):        # framed landscape: moon drifts, star twinkles
    im, d = S.canvas()
    d.rounded_rectangle([U(22), U(32), U(122), U(112)], radius=U(10), fill=255)
    d.rounded_rectangle([U(29), U(39), U(115), U(105)], radius=U(6), fill=0)
    d.polygon([(U(29), U(105)), (U(58), U(68)), (U(76), U(88)), (U(90), U(74)), (U(115), U(105))], fill=255)
    mx = 52 + 5 * math.sin(TAU * t)
    d.ellipse([U(mx - 7), U(48), U(mx + 7), U(62)], fill=255)
    sparkle(d, 100, 52, 6 * (0.45 + 0.55 * (0.5 + 0.5 * math.sin(TAU * t * 2))))
    return S.finish(im)

def build_extra(theme, out, prefix):
    cool, warm, alt = colors(theme)
    ts = [i / N for i in range(N)]
    anims = {'LIGHTS': [S.colorize(bulb(t), warm) for t in ts],
             'WALLPAPER': [S.colorize(wallpaper(t), cool) for t in ts]}
    for k, fr in anims.items():
        save_gif(fr, os.path.join(out, f'{prefix}_{k}.gif'))
    return anims
