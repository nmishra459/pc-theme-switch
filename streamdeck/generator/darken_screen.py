import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

src, dst, gain = sys.argv[1], sys.argv[2], float(sys.argv[3])
im = Image.open(src).convert('RGB')
a = np.asarray(im).astype(np.float32)
H, W = a.shape[:2]
quad0 = [(77, 528), (681, 368), (828, 1274), (436, 1631)]
cx = sum(x for x, _ in quad0) / 4; cy = sum(y for _, y in quad0) / 4
def grow(px):
    out = []
    for x, y in quad0:
        dx, dy = x - cx, y - cy; L = (dx * dx + dy * dy) ** 0.5
        out.append((x + dx / L * px, y + dy / L * px))
    return out
quad = grow(7)
mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).polygon(quad, fill=255)
mk_in = Image.new('L', (W, H), 0); ImageDraw.Draw(mk_in).polygon(grow(-10), fill=255)
hard = np.asarray(mk) > 0
mask = np.asarray(mk.filter(ImageFilter.GaussianBlur(2.5))).astype(np.float32)[..., None] / 255

# local backlight level: median of the screen at low res (ignores thin lines), filled outward, smoothed
f = 8
small = np.asarray(im.resize((W // f, H // f), Image.BILINEAR)).astype(np.float32)
sm = np.asarray(mk_in.resize((W // f, H // f), Image.NEAREST)) > 0
_, idx = ndimage.distance_transform_edt(~sm, return_indices=True)
bg = np.zeros_like(small)
for c in range(3):
    ch = small[..., c].copy()
    med = ndimage.median_filter(np.where(sm, ch, np.nan), size=15, mode='nearest') if False else None
    # nan-aware median via percentile on masked windows: approximate with grey opening (removes thin bright lines)
    ch_in = ch[idx[0], idx[1]]   # nearest-inside fill so edges don't skew the estimate
    op = ndimage.grey_opening(ch_in, size=(7, 7))          # drop thin bright features
    op = ndimage.grey_closing(op, size=(5, 5))             # drop thin dark gaps
    bg[..., c] = ndimage.gaussian_filter(op, 3)
bgfull = np.asarray(Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32)

# subtract the backlight haze, boost what remains (lines, glows, stars)
d0 = np.clip(a - bgfull * 1.02, 0, None)
broad = np.stack([ndimage.gaussian_filter(d0[..., c], 22) for c in range(3)], -1)
d0 = np.clip(d0 - broad * 0.75, 0, None)
d0 = np.clip(d0 - 3.0, 0, None) * (d0.max(-1, keepdims=True) > 5)
detail = 255 * (1 - np.exp(-d0 * gain / 255 * 1.6)) / 1.0
base = np.array([6, 6, 8], np.float32)
out_screen = np.clip(base + detail, 0, 255)
out = a * (1 - mask) + out_screen * mask
Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(dst, quality=95)
