"""Original (non-logo) Stream Deck icons for game launchers, drawn in each theme's colours."""
import sys, math
sys.path.insert(0, '/home/claude/tools')
import sdicons as S
from PIL import ImageFont
from sdtheme import colors

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
U = S.U

def label(d, text, y=120, size=15):
    f = ImageFont.truetype(FONT, U(size))
    w = d.textlength(text, font=f)
    d.text(((S.S * S.SS - w) / 2, U(y)), text, font=f, fill=255)

def sparkle(d, cx, cy, r, thin=0.18):
    pts = []
    for i in range(8):
        a = -math.pi / 2 + i * math.pi / 4
        rr = r if i % 2 == 0 else r * thin
        pts.append((U(cx + rr * math.cos(a)), U(cy + rr * math.sin(a))))
    d.polygon(pts, fill=255)

def genshin():
    im, d = S.canvas()
    sparkle(d, 72, 56, 40)
    sparkle(d, 108, 26, 10)
    sparkle(d, 38, 90, 7)
    label(d, 'GENSHIN')
    return S.finish(im)

def starrail():
    im, d = S.canvas()
    # rails converging to a horizon, with sleepers
    d.polygon([(U(22), U(108)), (U(32), U(108)), (U(68), U(52)), (U(65), U(52))], fill=255)
    d.polygon([(U(112), U(108)), (U(122), U(108)), (U(79), U(52)), (U(76), U(52))], fill=255)
    for t in (0.0, 0.3, 0.55, 0.75):
        y = 104 - t * 50; half = 50 - t * 40
        d.rectangle([U(72 - half), U(y - 2.5 + t), U(72 + half), U(y + 2.5 - t)], fill=255)
    sparkle(d, 72, 30, 20)
    label(d, 'STAR RAIL')
    return S.finish(im)

def zzz():
    im, d = S.canvas()
    def z(x, y, s, w):
        d.polygon([(U(x), U(y)), (U(x + s), U(y)), (U(x + s), U(y + w)), (U(x + w * 1.6), U(y + s - w)),
                   (U(x + s), U(y + s - w)), (U(x + s), U(y + s)), (U(x), U(y + s)), (U(x), U(y + s - w)),
                   (U(x + s - w * 1.6), U(y + w)), (U(x), U(y + w))], fill=255)
    z(22, 46, 50, 11)
    z(78, 30, 34, 8)
    z(106, 14, 22, 6)
    label(d, 'ZENLESS')
    return S.finish(im)

def build(theme, outdir, prefix):
    cool, warm, alt = colors(theme)
    out = {'GENSHIN': S.colorize(genshin(), cool), 'HSR': S.colorize(starrail(), warm), 'ZZZ': S.colorize(zzz(), cool)}
    for k, im in out.items():
        im.save(f'{outdir}/{prefix}_{k}.png')
    return out
