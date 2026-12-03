"""Themed Stream Deck icon sets, reusing the drawing/recolor helpers from sdicons."""
import os, sys
sys.path.insert(0, '/home/claude/tools')
import numpy as np
import sdicons as S
from theme import THEMES

def colors(theme):
    cool = THEMES[theme]['rgb_cool']; warm = THEMES[theme]['rgb_warm']
    alt = warm if warm != cool else (150, 150, 160)    # second state color: neutral gray when the theme is one hue
    return cool, warm, alt

def audio(p, active, inactive):
    a = S.load(p)
    r, g = a[..., 0], a[..., 1]
    green = np.clip((g - r) * 1.5, 0, 1); red = np.clip((r - g) * 1.5, 0, 1)
    c = np.asarray(S.colorize(green, active)).astype(np.float32)
    d = np.asarray(S.colorize(red, inactive)).astype(np.float32)
    ca, da = c[..., 3:] / 255, d[..., 3:] / 255
    outa = ca + da * (1 - ca)
    rgb = (c[..., :3] * ca + d[..., :3] * da * (1 - ca)) / np.maximum(outa, 1e-6)
    from PIL import Image
    return Image.fromarray(np.dstack([rgb, outa * 255]).astype(np.uint8), 'RGBA')

def build(theme, out, prefix):
    os.makedirs(out, exist_ok=True)
    cool, warm, alt = colors(theme)
    P, A = S.P, S.A
    icons = {
        'REC': S.mono(P + 'DJSICFG9C10AP9LQWS49O19ER4Z.png', warm),
        'POWER': S.mono(P + 'R2H2RLCTID1JD2AE82CW69L8T0Z.png', warm),
        'OBS': S.obs_logo(P + '0PWGTTDKMP5JP1E40WDTBVHI14Z.png', cool),
        'TWITCH': S.twitch(P + '9EK0P7251P64RFNR2F36CKWHSOZ.png', cool),
        'CLOSE': S.mono(P + '5Q58RKVNMH6BD6F74WHS2O9NQ8Z.png', warm),
        'SLEEP': S.colorize(S.moon(), cool),
        'WAVE0': S.colorize(S.mic(), cool),
        'WAVE1': S.colorize(S.mic(True), alt),
        'OBSSTREAM0': S.colorize(S.broadcast(), cool),
        'OBSSTREAM1': S.colorize(S.broadcast(), alt),
        'AUDIO0': audio(A + 'headphones@2x.png', cool, alt),
        'AUDIO1': audio(A + 'speakers@2x.png', cool, alt),
    }
    names = {}
    for k, im in icons.items():
        n = f'{prefix}_{k}.png'; im.save(os.path.join(out, n)); names[k] = n
    return icons, names
