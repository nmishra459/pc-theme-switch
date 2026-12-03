"""Wallpaper Engine scene.pkg extract / pack.
Format: [u32 len][magic str][u32 count] then count x ([u32 len][name][u32 offset][u32 size]); data follows header, offsets relative to header end.
"""
import struct, sys, os

def rd_str(f):
    n = struct.unpack('<I', f.read(4))[0]
    return f.read(n).decode('utf-8')

def extract(pkg, out):
    with open(pkg, 'rb') as f:
        magic = rd_str(f)
        count = struct.unpack('<I', f.read(4))[0]
        entries = []
        for _ in range(count):
            name = rd_str(f)
            off, size = struct.unpack('<II', f.read(8))
            entries.append((name, off, size))
        base = f.tell()
        for name, off, size in entries:
            f.seek(base + off)
            p = os.path.join(out, name)
            os.makedirs(os.path.dirname(p) or out, exist_ok=True)
            with open(p, 'wb') as o:
                o.write(f.read(size))
    print(magic, count)
    for e in entries:
        print(e[2], e[0])

def pack(src, pkg, magic='PKGV0001'):
    files = []
    for root, _, names in os.walk(src):
        for n in names:
            full = os.path.join(root, n)
            files.append((os.path.relpath(full, src).replace(os.sep, '/'), full))
    files.sort()
    hdr = bytearray()
    def ws(s):
        b = s.encode('utf-8'); hdr.extend(struct.pack('<I', len(b))); hdr.extend(b)
    ws(magic); hdr.extend(struct.pack('<I', len(files)))
    off = 0
    for rel, full in files:
        sz = os.path.getsize(full)
        ws(rel); hdr.extend(struct.pack('<II', off, sz)); off += sz
    with open(pkg, 'wb') as o:
        o.write(hdr)
        for _, full in files:
            with open(full, 'rb') as i:
                o.write(i.read())

if __name__ == '__main__':
    if sys.argv[1] == 'x':
        extract(sys.argv[2], sys.argv[3])
    else:
        pack(sys.argv[2], sys.argv[3], *(sys.argv[4:5]))
