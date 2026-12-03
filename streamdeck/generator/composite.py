import sys, json, numpy as np
sys.path.insert(0, '/home/claude/tools')
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from align import warp, PH

fit = json.load(open('/home/claude/photo/fit.json'))
rect, quad = fit['rect'], [tuple(p) for p in fit['quad']]
photo = Image.open(PH).convert('RGB')
W, H = photo.size
P = np.asarray(photo).astype(np.float32)

EXPO = float(sys.argv[2]) if len(sys.argv) > 2 else 0.9
HAZE = float(sys.argv[3]) if len(sys.argv) > 3 else 0.07
out_path = sys.argv[1]

# --- mask (slightly grown so the photo's bright edge strip is covered) ---
cx = sum(x for x, _ in quad) / 4; cy = sum(y for _, y in quad) / 4
def grow(px):
    o = []
    for x, y in quad:
        dx, dy = x - cx, y - cy; L = (dx * dx + dy * dy) ** 0.5; o.append((x + dx / L * px, y + dy / L * px))
    return o
mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).polygon(grow(10), fill=255)
mk_in = Image.new('L', (W, H), 0); ImageDraw.Draw(mk_in).polygon(grow(1), fill=255)
inner = np.asarray(mk_in.filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32)[..., None] / 255
mask = np.asarray(mk.filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32)[..., None] / 255
hard = np.asarray(mk).astype(np.float32)[..., None] / 255

# --- the actual wallpaper, warped onto the screen ---
wall = Image.open('/home/claude/photo/wall_full.png').convert('RGB')
R = np.asarray(warp(wall, rect, quad, (W, H))).astype(np.float32) / 255

# display -> camera response, matched to how the main monitor came out
lin = R ** 1.15 * EXPO
# camera softness
lin = np.stack([ndimage.gaussian_filter(lin[..., c], 0.9) for c in range(3)], -1)
# bloom from bright parts (like the main monitor's glow)
bright = np.clip(lin - 0.45, 0, None)
bloom = np.stack([ndimage.gaussian_filter(bright[..., c], 7) * 0.9 + ndimage.gaussian_filter(bright[..., c], 28) * 0.6 for c in range(3)], -1)
img = lin + bloom
# LCD black level + a little of the photo's own backlight gradient (keeps the real lighting falloff)
black = np.array([8, 10, 14], np.float32) / 255
lowpass = np.stack([ndimage.gaussian_filter(P[..., c], 40) for c in range(3)], -1) / 255
lp_lum = lowpass.mean(-1, keepdims=True)
haze = lp_lum * HAZE * np.array([0.95, 1.0, 1.08], np.float32)
img = black + haze + img * (1 - black) * inner
img = np.clip(img, 0, 1) * 255

# grain matched to the photo (estimated in the main monitor's dark area)
patch = P[800:1000, 1500:1700]
hp = patch - np.stack([ndimage.gaussian_filter(patch[..., c], 2) for c in range(3)], -1)
sigma = 1.2
rng = np.random.default_rng(7)
lum_noise = rng.normal(0, sigma, (H, W, 1)); chroma = rng.normal(0, sigma * 0.35, (H, W, 3))
img = img + lum_noise + chroma

# soften the light spill the washed-out screen threw on nearby surfaces
halo = np.asarray(mk.filter(ImageFilter.GaussianBlur(45))).astype(np.float32)[..., None] / 255
spill = np.clip(halo - hard, 0, 1)
Pd = P * (1 - 0.45 * spill)
# edge strip: keep the photo where it was already dark (bezel), replace only where it is brighter than the screen black
strip = mask * (1 - inner)
edge_dark = np.minimum(P, img)
img = img * inner + (edge_dark * (1 - inner))

out = Pd * (1 - mask) + img * mask
Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(out_path, quality=95, subsampling=0)
print('grain sigma', round(sigma, 2))
