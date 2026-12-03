"""Read/write Wallpaper Engine TEXV0005 textures that embed FreeImage images (JPEG/PNG) per mip."""
import struct, sys

def parse(path):
    d = open(path, 'rb').read()
    p = 0
    def cstr():
        nonlocal p
        e = d.index(b'\x00', p); s = d[p:e]; p = e + 1; return s
    assert cstr() == b'TEXV0005'; assert cstr() == b'TEXI0001'
    texi = d[p:p+28]; p += 28
    texb = cstr()
    img_count, fi_fmt = struct.unpack('<ii', d[p:p+8]); p += 8
    images = []
    for _ in range(img_count):
        mc = struct.unpack('<i', d[p:p+4])[0]; p += 4
        mips = []
        for _ in range(mc):
            w, h, comp, usz, sz = struct.unpack('<iiiii', d[p:p+20]); p += 20
            mips.append(dict(w=w, h=h, comp=comp, usz=usz, data=d[p:p+sz])); p += sz
        images.append(mips)
    return dict(texi=texi, texb=texb, fi_fmt=fi_fmt, images=images, tail=d[p:])

def write(t, path):
    out = bytearray(b'TEXV0005\x00TEXI0001\x00')
    out += t['texi'] + t['texb'] + b'\x00'
    out += struct.pack('<ii', len(t['images']), t['fi_fmt'])
    for mips in t['images']:
        out += struct.pack('<i', len(mips))
        for m in mips:
            out += struct.pack('<iiiii', m['w'], m['h'], 0, 0, len(m['data'])) + m['data']
    out += t['tail']
    open(path, 'wb').write(out)

if __name__ == '__main__':
    t = parse(sys.argv[1])
    print('texi', struct.unpack('<7i', t['texi']), t['texb'], 'fi', t['fi_fmt'], 'tail', len(t['tail']))
    for i, mips in enumerate(t['images']):
        for j, m in enumerate(mips):
            print(i, j, m['w'], m['h'], m['comp'], len(m['data']), m['data'][:4])
            if len(sys.argv) > 2:
                open(f"{sys.argv[2]}_{j}.jpg", 'wb').write(m['data'])
