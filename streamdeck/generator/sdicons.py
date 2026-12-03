import os, numpy as np
from PIL import Image, ImageDraw, ImageFilter

CYAN = (0, 229, 255)
RED = (255, 45, 60)
S = 144          # Stream Deck MK.2 @2x key size
SS = 4           # supersample for drawn icons

P = '/mnt/user-data/uploads/ProfilesV3/22DC9C1B-BF0A-4EC9-BB61-2D300E4E7292.sdProfile/Profiles/82531121-5AEB-4B37-987D-B9F9CE50AD5B/Images/'
A = '/mnt/user-data/uploads/Plugins/com.fredemmott.audiooutputswitch.sdPlugin/'

def colorize(mask, color, white=None, glow=True):
    """mask: float HxW 0..1 -> RGBA in color with soft glow. white: optional mask kept white."""
    m = np.clip(mask, 0, 1)
    if glow:
        g = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(S * 0.045))
        g = np.asarray(g).astype(np.float32) / 255 * 0.65
    else:
        g = np.zeros_like(m)
    alpha = np.maximum(m, g)
    rgb = np.zeros(m.shape + (3,), np.float32) + np.array(color, np.float32)
    if white is not None:
        w = np.clip(white, 0, 1)[..., None]
        rgb = rgb * (1 - w) + 255 * w
        alpha = np.maximum(alpha, white)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8), 'RGBA')

def load(p, scale=1.0, bg=(0, 0, 0, 0)):
    n = int(round(S * scale))
    im = Image.open(p).convert('RGBA').resize((n, n), Image.LANCZOS)
    if scale > 1:
        o = (n - S) // 2; im = im.crop((o, o, o + S, o + S))
    else:
        c = Image.new('RGBA', (S, S), bg); c.paste(im, ((S - n) // 2, (S - n) // 2)); im = c
    return np.asarray(im).astype(np.float32) / 255

def glyph_mask(a):
    """alpha * brightness (white/gray glyph on transparent)"""
    lum = a[..., :3].max(-1)
    return a[..., 3] * np.clip(lum / max(lum[a[..., 3] > 0.5].max() if (a[..., 3] > 0.5).any() else 1, 1e-3), 0, 1)

def mono(p, color):
    return colorize(glyph_mask(load(p)), color)

def obs_logo(p, color):
    a = load(p, 0.74, bg=(255, 255, 255, 255))
    lum = a[..., :3].mean(-1)
    return colorize(1 - lum, color)       # black disk -> colored disk; white swirl + bg -> clear

def twitch(p, color):
    a = load(p, 1.35)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    sat = a[..., :3].max(-1) - a[..., :3].min(-1)
    purple = a[..., 3] * np.clip(sat * 3, 0, 1)
    white = a[..., 3] * np.clip(1 - sat * 3, 0, 1) * np.clip((a[..., :3].min(-1) - 0.5) * 2, 0, 1)
    return colorize(purple, color, white=white)

def audio(p):
    a = load(p)
    r, g = a[..., 0], a[..., 1]
    green = np.clip((g - r) * 1.5, 0, 1)
    red = np.clip((r - g) * 1.5, 0, 1)
    c = np.asarray(colorize(green, CYAN)).astype(np.float32)
    d = np.asarray(colorize(red, RED)).astype(np.float32)
    # 'over' composite
    ca, da = c[..., 3:] / 255, d[..., 3:] / 255
    outa = ca + da * (1 - ca)
    rgb = (c[..., :3] * ca + d[..., :3] * da * (1 - ca)) / np.maximum(outa, 1e-6)
    return Image.fromarray(np.dstack([rgb, outa * 255]).astype(np.uint8), 'RGBA')

# ---------- original drawn glyphs ----------
def canvas():
    im = Image.new('L', (S * SS, S * SS), 0); return im, ImageDraw.Draw(im)

def finish(im):
    return np.asarray(im.resize((S, S), Image.LANCZOS)).astype(np.float32) / 255

def U(v): return int(v * SS * S / 144)

def moon():
    im, d = canvas()
    d.ellipse([U(38), U(34), U(110), U(106)], fill=255)
    d.ellipse([U(58), U(22), U(124), U(88)], fill=0)
    for x, y, r in [(100, 50, 4.5), (112, 74, 3.2), (86, 38, 2.6)]:
        d.ellipse([U(x - r), U(y - r), U(x + r), U(y + r)], fill=255)
    return finish(im)

def mic(slash=False):
    im, d = canvas()
    d.rounded_rectangle([U(56), U(26), U(88), U(84)], radius=U(16), fill=255)
    d.arc([U(44), U(46), U(100), U(98)], 0, 180, fill=255, width=U(7))
    d.line([U(72), U(98), U(72), U(114)], fill=255, width=U(7))
    d.line([U(56), U(116), U(88), U(116)], fill=255, width=U(7))
    if slash:
        d.line([U(36), U(30), U(108), U(118)], fill=0, width=U(16))
        d.line([U(36), U(30), U(108), U(118)], fill=255, width=U(7))
    return finish(im)

def broadcast():
    im, d = canvas()
    cx, cy = 72, 72
    d.ellipse([U(cx - 11), U(cy - 11), U(cx + 11), U(cy + 11)], fill=255)
    for r in (26, 42):
        d.arc([U(cx - r), U(cy - r), U(cx + r), U(cy + r)], -45, 45, fill=255, width=U(7))
        d.arc([U(cx - r), U(cy - r), U(cx + r), U(cy + r)], 135, 225, fill=255, width=U(7))
    return finish(im)

def build(out):
    os.makedirs(out, exist_ok=True)
    icons = {
        # existing custom images (same filenames, recolored)
        '0PWGTTDKMP5JP1E40WDTBVHI14Z.png': obs_logo(P + '0PWGTTDKMP5JP1E40WDTBVHI14Z.png', CYAN),
        '5Q58RKVNMH6BD6F74WHS2O9NQ8Z.png': mono(P + '5Q58RKVNMH6BD6F74WHS2O9NQ8Z.png', RED),
        '9EK0P7251P64RFNR2F36CKWHSOZ.png': twitch(P + '9EK0P7251P64RFNR2F36CKWHSOZ.png', CYAN),
        'DJSICFG9C10AP9LQWS49O19ER4Z.png': mono(P + 'DJSICFG9C10AP9LQWS49O19ER4Z.png', RED),
        'R2H2RLCTID1JD2AE82CW69L8T0Z.png': mono(P + 'R2H2RLCTID1JD2AE82CW69L8T0Z.png', RED),
        # new images for keys that used plugin/system defaults
        'CR_SLEEP.png': colorize(moon(), CYAN),
        'CR_WAVE0.png': colorize(mic(), CYAN),
        'CR_WAVE1.png': colorize(mic(True), RED),
        'CR_OBSSTREAM0.png': colorize(broadcast(), CYAN),
        'CR_OBSSTREAM1.png': colorize(broadcast(), RED),
        'CR_AUDIO0.png': audio(A + 'headphones@2x.png'),
        'CR_AUDIO1.png': audio(A + 'speakers@2x.png'),
    }
    for n, im in icons.items():
        im.save(os.path.join(out, n))
    return icons

if __name__ == '__main__':
    import sys
    icons = build(sys.argv[1])
    # preview laid out like the deck (col,row)
    layout = {(1, 0): 'DJSICFG9C10AP9LQWS49O19ER4Z.png', (2, 0): 'CR_SLEEP.png', (3, 0): 'R2H2RLCTID1JD2AE82CW69L8T0Z.png',
              (1, 1): 'CR_WAVE0.png', (2, 1): 'CR_OBSSTREAM0.png', (3, 1): '0PWGTTDKMP5JP1E40WDTBVHI14Z.png',
              (1, 2): 'CR_AUDIO0.png', (2, 2): '9EK0P7251P64RFNR2F36CKWHSOZ.png', (3, 2): '5Q58RKVNMH6BD6F74WHS2O9NQ8Z.png'}
    G = 16; W = 5 * S + 6 * G; H = 3 * S + 4 * G
    deck = Image.new('RGBA', (W, H + S + 2 * G), (28, 28, 30, 255))
    def key(x, y, n):
        k = Image.new('RGBA', (S, S), (0, 0, 0, 255)); k.alpha_composite(icons[n]); deck.paste(k, (x, y))
    for (c, r), n in layout.items():
        key(G + c * (S + G), G + r * (S + G), n)
    # alternate states row
    for i, n in enumerate(['CR_WAVE1.png', 'CR_OBSSTREAM1.png', 'CR_AUDIO1.png']):
        key(G + (i + 1) * (S + G), H + G, n)
    deck.convert('RGB').save(sys.argv[2])
