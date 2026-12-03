import sys, numpy as np
from PIL import Image
sys.path.insert(0,'/home/claude/tools')
from recolor2 import snap, rgb2hsv, smooth

def dull_k(v):
    # darken dark navy tones toward black, leave mid/bright tones (suit, stars) alone
    return 0.55 + 0.45 * smooth(0.18, 0.45, v)

def treat(rgb_u8):
    a = rgb_u8.astype(np.float32) / 255.0
    h, s, v = rgb2hsv(a)
    vivid = smooth(0.42, 0.62, s * smooth(0.12, 0.3, v))[..., None]   # vivid = saturated AND not too dark
    col = snap(rgb_u8, neutral_keep=0.0).astype(np.float32) / 255.0
    gray = a.mean(-1, keepdims=True)
    neutral = np.repeat(gray * dull_k(v)[..., None], 3, -1)
    out = col * vivid + neutral * (1 - vivid)
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)

def do_bg(im):
    return Image.fromarray(treat(np.array(im.convert('RGB'))))

def do_ch(im):
    a = np.array(im.convert('RGBA'))
    return Image.fromarray(np.dstack([treat(a[..., :3]), a[..., 3]]))
