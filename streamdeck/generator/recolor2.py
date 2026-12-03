"""Two-tone hue snap: cool-ish hues (yellow-green..blue) -> cyan, warm-ish (violet..magenta..orange) -> red.
Low-saturation pixels are pushed toward neutral gray so only the vivid bits carry color."""
import numpy as np

def rgb2hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(-1); mn = a.min(-1); d = mx - mn
    h = np.zeros_like(mx); m = d > 1e-6
    rm = m & (mx == r); gm = m & (mx == g) & ~rm; bm = m & ~rm & ~gm
    h[rm] = (60 * ((g - b)[rm] / d[rm])) % 360
    h[gm] = 60 * ((b - r)[gm] / d[gm]) + 120
    h[bm] = 60 * ((r - g)[bm] / d[bm]) + 240
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx

def hsv2rgb(h, s, v):
    c = v * s; hp = h / 60.0; x = c * (1 - np.abs(hp % 2 - 1)); z = np.zeros_like(c)
    i = np.floor(hp).astype(int) % 6; cs = [i == k for k in range(6)]
    R = np.select(cs, [c, x, z, z, x, c]); G = np.select(cs, [x, c, c, x, z, z]); B = np.select(cs, [z, z, x, c, c, x])
    m = v - c
    return np.stack([R + m, G + m, B + m], -1)

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

CYAN, RED = 188.0, 357.0

def snap(rgb_u8, neutral_below=0.30, neutral_keep=0.15, sat_boost=1.15, split_center=150.0):
    a = rgb_u8.astype(np.float32) / 255.0
    h, s, v = rgb2hsv(a)
    wc = 0.5 + 0.5 * np.cos(np.radians(h - split_center))   # 1 = cool side
    wc = smooth(0.4, 0.6, wc)                                 # snap hard so no muddy in-betweens
    nh = np.where(wc >= 0.5, CYAN, RED)
    # crossfade at the boundary in RGB rather than hue to avoid passing through green/purple
    vivid = smooth(neutral_below * 0.5, neutral_below, s)     # 0 for dull pixels
    ns = np.clip(s * sat_boost, 0, 1) * (neutral_keep + (1 - neutral_keep) * vivid)
    cyan = hsv2rgb(np.full_like(h, CYAN), ns, v)
    red = hsv2rgb(np.full_like(h, RED), ns, v)
    out = cyan * wc[..., None] + red * (1 - wc[..., None])
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)
