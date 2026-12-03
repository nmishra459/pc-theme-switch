"""Generic two-tone theming used for every asset.
Each theme maps 'warm' source colors (reds/oranges/pinks/yellows) and 'cool' source colors (cyans/greens/blues/purples)
to a (hue, saturation multiplier, value multiplier) target. Low-saturation pixels go neutral."""
import numpy as np
from recolor2 import rgb2hsv, hsv2rgb, smooth

THEMES = {
    'cyanred': {'warm': (357, 1.00, 1.00), 'cool': (188, 1.00, 1.00), 'rgb_warm': (255, 45, 60),  'rgb_cool': (0, 229, 255)},
    'purple':  {'warm': (264, 1.00, 1.00), 'cool': (264, 1.00, 1.00), 'rgb_warm': (130, 60, 255), 'rgb_cool': (130, 60, 255)},
    'cyan':    {'warm': (180, 0.45, 1.05), 'cool': (191, 1.00, 1.00), 'rgb_warm': (170, 250, 255), 'rgb_cool': (0, 210, 255)},
    'bw':      {'warm': (0, 0.00, 1.10), 'cool': (0, 0.00, 1.10), 'rgb_warm': (255, 255, 255), 'rgb_cool': (255, 255, 255)},
}
LABEL = {'cyanred': 'Cyan & Red', 'purple': 'Purple', 'cyan': 'Cyan', 'bw': 'Black & White'}

def tone(rgb_u8, theme, warm_center=330.0, lo=0.4, hi=0.6, sat_boost=1.15):
    """Return themed RGB float 0..1 (full color, no neutralizing)."""
    t = THEMES[theme]
    a = rgb_u8.astype(np.float32) / 255.0
    h, s, v = rgb2hsv(a)
    w = smooth(lo, hi, 0.5 + 0.5 * np.cos(np.radians(h - warm_center)))[..., None]
    outs = []
    for key in ('warm', 'cool'):
        th, sm, vm = t[key]
        outs.append(hsv2rgb(np.full_like(h, th), np.clip(s * sat_boost * sm, 0, 1), np.clip(v * vm, 0, 1)))
    return np.clip(outs[0] * w + outs[1] * (1 - w), 0, 1), h, s, v
