"""Theme-aware versions of the black hole, spaceman, AIO and icon recolors."""
import sys, numpy as np
sys.path.insert(0, '/home/claude/tools')
from PIL import Image
from theme import tone, THEMES
from recolor2 import smooth
from spaceman import dull_k

def _rgb(x): return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)

# ---------- black hole (same structure as finalize.process) ----------
def blackhole(im, theme):
    a = np.array(im.convert('RGB'))
    rec, *_ = tone(a, theme, warm_center=30, lo=0.35, hi=0.65, sat_boost=1.15)
    rec = rec * 255
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = 0.51 * W, 0.45 * H
    th = np.radians(-35)
    dx, dy = (xx - cx) / W, (yy - cy) / W
    u = dx * np.cos(th) - dy * np.sin(th); v = dx * np.sin(th) + dy * np.cos(th)
    r = np.sqrt((u / 0.26) ** 2 + (v / 0.36) ** 2)
    radial = 1 - smooth(0.75, 1.25, r)
    lum = rec.max(-1) / 255.0
    bright = smooth(0.10, 0.30, lum)
    keep = (radial * (0.35 + 0.65 * bright))[..., None]
    gray = rec.mean(-1, keepdims=True)
    out = rec * keep + gray * 0.6 * (1 - keep)
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8))

# ---------- spaceman (same structure as spaceman.treat / static 4K variant) ----------
def spaceman_rgb(rgb_u8, theme, static=False):
    if static:
        sat_boost, vivid_rng, vgate = 1.35, (0.28, 0.48), (0.08, 0.22)
    else:
        sat_boost, vivid_rng, vgate = 1.15, (0.42, 0.62), (0.12, 0.30)
    a = rgb_u8.astype(np.float32) / 255.0
    col, h, s, v = tone(rgb_u8, theme, warm_center=330, lo=0.4, hi=0.6, sat_boost=sat_boost)
    # match snap(neutral_keep=0): dull pixels inside the colored layer lose saturation
    inner = smooth(0.15, 0.30, s)[..., None]
    gray_c = col.max(-1, keepdims=True)
    col = gray_c + (col - gray_c) * inner
    vivid = smooth(vivid_rng[0], vivid_rng[1], s * smooth(vgate[0], vgate[1], v))[..., None]
    neutral = np.repeat(a.mean(-1, keepdims=True) * dull_k(v)[..., None], 3, -1)
    return _rgb(col * vivid + neutral * (1 - vivid))

def spaceman_bg(im, theme):
    return Image.fromarray(spaceman_rgb(np.array(im.convert('RGB')), theme))

def spaceman_ch(im, theme):
    a = np.array(im.convert('RGBA'))
    return Image.fromarray(np.dstack([spaceman_rgb(a[..., :3], theme), a[..., 3]]))

def spaceman_static(im, theme):
    return Image.fromarray(spaceman_rgb(np.array(im.convert('RGB')), theme, static=True))

# ---------- generic two-tone for already red/cyan art (AIO HUD) ----------
def from_cyanred(rgb_u8, theme):
    """Source art is red/cyan already: red -> theme warm, cyan -> theme cool, neutrals untouched."""
    col, h, s, v = tone(rgb_u8, theme, warm_center=0, lo=0.4, hi=0.6, sat_boost=1.0)
    a = rgb_u8.astype(np.float32) / 255.0
    keep = smooth(0.08, 0.25, s)[..., None]        # leave grays/blacks as they are
    return _rgb(col * keep + a * (1 - keep))

# particle colors (Wallpaper Engine colorn strings)
def colorn(theme, which):
    r, g, b = THEMES[theme]['rgb_' + which]
    return f'{r/255:.5f} {g/255:.5f} {b/255:.5f}'

def colorn_scaled(theme, which, k):
    r, g, b = THEMES[theme]['rgb_' + which]
    return f'{r/255*k:.5f} {g/255*k:.5f} {b/255*k:.5f}'
