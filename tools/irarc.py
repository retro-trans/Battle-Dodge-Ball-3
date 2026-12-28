"""def_arc.irarc / .irlst archive: list, unpack, rebuild.

irlst: u32 count, then count * (u32 id, u32 offset, u32 size, u32 type).

usage: irarc.py list ARC LST
       irarc.py unpack ARC LST OUTDIR
"""
import collections
import os
import struct
import sys


def read(arc, lst):
    a = open(arc, 'rb').read()
    l = open(lst, 'rb').read()
    n, = struct.unpack_from('<I', l)
    ents = [struct.unpack_from('<4I', l, 4 + i * 16) for i in range(n)]
    return a, l, [(i, o, s, t, a[o:o + s]) for i, o, s, t in ents]


def write(entries):
    """entries: [(id, type, bytes)] -> (arc, lst), members packed 4-aligned."""
    arc = bytearray()
    lst = bytearray(struct.pack('<I', len(entries)))
    for i, t, d in entries:
        while len(arc) % 4:
            arc.append(0)
        lst += struct.pack('<4I', i, len(arc), len(d), t)
        arc += d
    return bytes(arc), bytes(lst)


if __name__ == '__main__':
    a, l, E = read(*sys.argv[2:4])
    if sys.argv[1] == 'list':
        for i, o, s, t, d in E:
            print(f'{i:05x} {o:8x} {s:8x} t{t} {d[:4].hex()} {d[16:28]!r}')
        na, nl = write([(e[0], e[3], e[4]) for e in E])
        print('arc size', len(a), 'end', max(e[1] + e[2] for e in E), 'lst', len(l), 4 + 16 * len(E))
        print('rebuild identical:', na == a, nl == l)
        print(collections.Counter(e[3] for e in E))
    else:
        os.makedirs(sys.argv[4], exist_ok=True)
        for i, o, s, t, d in E:
            open(os.path.join(sys.argv[4], f'{i:05x}_t{t}.bin'), 'wb').write(d)
