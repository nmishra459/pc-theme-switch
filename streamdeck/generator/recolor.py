"""Hue-remap recolor: warm tones (orange/gold) -> WARM_TARGET, cool tones (purple/blue) -> COOL_TARGET.
usage: recolor.py in.jpg out.jpg warm_hue_deg cool_hue_deg [sat_boost]
"""
import sys
import numpy as np
from PIL import Image

def remap(rgb, warm_h, cool_h, sat_boost=1.15):
    a = rgb.astype(np.float32) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(-1); mn = a.min(-1); d = mx - mn
    # hue in degrees
    h = np.zeros_like(mx)
    m = d > 1e-6
    rm = m & (mx == r); gm = m & (mx == g) & ~rm; bm = m & ~rm & ~gm
    h[rm] = (60 * ((g - b)[rm] / d[rm])) % 360
    h[gm] = 60 * ((b - r)[gm] / d[gm]) + 120
    h[bm] = 60 * ((r - g)[bm] / d[bm]) + 240
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    v = mx
    # warmth weight: 1 for hues near 30 (orange/gold), 0 for hues near 270 (violet); smooth via cosine
    w = 0.5 + 0.5 * np.cos(np.radians(h - 30))
    w = np.clip((w - 0.35) / 0.3, 0, 1)        # sharpen the split
    w = w * w * (3 - 2 * w)
    # blend target hues on the unit circle
    hx = w * np.cos(np.radians(warm_h)) + (1 - w) * np.cos(np.radians(cool_h))
    hy = w * np.sin(np.radians(warm_h)) + (1 - w) * np.sin(np.radians(cool_h))
    nh = np.degrees(np.arctan2(hy, hx)) % 360
    ns = np.clip(s * sat_boost, 0, 1)
    # hsv -> rgb
    c = v * ns
    hp = nh / 60.0
    x = c * (1 - np.abs(hp % 2 - 1))
    z = np.zeros_like(c)
    i = np.floor(hp).astype(int) % 6
    conds = [i == k for k in range(6)]
    R = np.select(conds, [c, x, z, z, x, c]); G = np.select(conds, [x, c, c, x, z, z]); B = np.select(conds, [z, z, x, c, c, x])
    mm = v - c
    out = np.stack([R + mm, G + mm, B + mm], -1)
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)

if __name__ == '__main__':
    src, dst, wh, ch = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    sb = float(sys.argv[5]) if len(sys.argv) > 5 else 1.15
    im = np.array(Image.open(src).convert('RGB'))
    Image.fromarray(remap(im, wh, ch, sb)).save(dst, quality=95)
