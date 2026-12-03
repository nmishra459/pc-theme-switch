import sys, numpy as np
from PIL import Image
sys.path.insert(0, '/home/claude/tools')
from recolor import remap

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def process(im):
    a = np.array(im.convert('RGB'))
    rec = remap(a, 2, 188, 1.15).astype(np.float32)
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = 0.51 * W, 0.45 * H
    # ellipse tilted ~ -35deg to follow the swirl
    th = np.radians(-35)
    dx, dy = (xx - cx) / W, (yy - cy) / W
    u = dx * np.cos(th) - dy * np.sin(th); v = dx * np.sin(th) + dy * np.cos(th)
    r = np.sqrt((u / 0.26) ** 2 + (v / 0.36) ** 2)
    radial = 1 - smooth(0.75, 1.25, r)
    lum = rec.max(-1) / 255.0
    bright = smooth(0.10, 0.30, lum)
    keep = (radial * (0.35 + 0.65 * bright))[..., None]
    gray = rec.mean(-1, keepdims=True)
    neutral = gray * 0.6   # dark, colorless background
    out = rec * keep + neutral * (1 - keep)
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8))

if __name__ == '__main__':
    process(Image.open(sys.argv[1])).save(sys.argv[2], quality=int(sys.argv[3]) if len(sys.argv) > 3 else 95)
