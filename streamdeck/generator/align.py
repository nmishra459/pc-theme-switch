import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

PH = '/mnt/user-data/uploads/7337e312-image.jpg'
QUAD = [(77, 528), (681, 368), (828, 1274), (436, 1631)]   # TL, TR, BR, BL of the side screen in the photo

def homography(src, dst):
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, Vt = np.linalg.svd(np.array(A, float)); H = Vt[-1].reshape(3, 3); return H / H[2, 2]

def warp(src_img, rect, quad, size):
    """Map source rectangle rect=(x0,y0,x1,y1) of src_img onto quad in an output of `size`."""
    x0, y0, x1, y1 = rect
    H = homography(quad, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])   # output -> source
    coeffs = H.flatten()[:8]
    return src_img.transform(size, Image.PERSPECTIVE, coeffs, Image.BICUBIC)

def edges(lum):
    g = np.hypot(ndimage.sobel(lum, 0), ndimage.sobel(lum, 1))
    return ndimage.gaussian_filter(g, 1.5)

if __name__ == '__main__':
    ph = Image.open(PH).convert('L')
    W, H = ph.size
    f = 4
    phs = np.asarray(ph.resize((W // f, H // f), Image.BILINEAR)).astype(np.float32)
    q = [(x / f, y / f) for x, y in QUAD]
    mk = Image.new('L', (W // f, H // f), 0); ImageDraw.Draw(mk).polygon(q, fill=255)
    m = ndimage.binary_erosion(np.asarray(mk) > 0, iterations=4)
    ep = edges(phs); ep = (ep - ep[m].mean()) / ep[m].std()
    wall = Image.open('/home/claude/photo/wall_full.png').convert('L')
    best = None
    for hfrac in (1.0, 0.95, 0.9, 0.85):
        hh = 1440 * hfrac
        for aspect in (9 / 16, 10 / 16, 0.5):
            ww = hh * aspect
            for cx in range(3500, 4300, 20):
                for cy in (720,) if hfrac == 1 else (600, 720, 840):
                    rect = (cx - ww / 2, cy - hh / 2, cx + ww / 2, cy + hh / 2)
                    if rect[1] < 0 or rect[3] > 1440: continue
                    wr = np.asarray(warp(wall, rect, q, (W // f, H // f))).astype(np.float32)
                    ew = edges(wr); ew = (ew - ew[m].mean()) / (ew[m].std() + 1e-6)
                    s = float((ep[m] * ew[m]).mean())
                    if best is None or s > best[0]: best = (s, rect, hfrac, aspect)
    print(best)
