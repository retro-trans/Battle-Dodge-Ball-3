"""List or extract an ISO9660 image (read-only).

usage: isols.py ISO [OUTDIR]
"""
import os
import struct
import sys


def walk(f, lba, size, path=''):
    """Yield (path, lba, size, directory-record offset) for every file."""
    f.seek(lba * 2048)
    d = f.read(size)
    p = 0
    while p < len(d):
        n = d[p]
        if n == 0:
            p = (p // 2048 + 1) * 2048
            continue
        l, = struct.unpack_from('<I', d, p + 2)
        s, = struct.unpack_from('<I', d, p + 10)
        nm = d[p + 33:p + 33 + d[p + 32]]
        if nm not in (b'\0', b'\1'):
            full = path + '/' + nm.decode('ascii', 'replace').split(';')[0]
            if d[p + 25] & 2:
                yield from walk(f, l, s, full)
            else:
                yield full, l, s, lba * 2048 + p
        p += n


def files(iso):
    f = open(iso, 'rb')
    f.seek(0x8000)
    v = f.read(2048)
    assert v[1:6] == b'CD001', 'not an ISO9660 image'
    l, = struct.unpack_from('<I', v, 156 + 2)
    s, = struct.unpack_from('<I', v, 156 + 10)
    return f, list(walk(f, l, s))


def main():
    f, entries = files(sys.argv[1])
    for n, l, s, _ in sorted(entries, key=lambda x: x[1]):
        print(f'{l:8d} {s:11d} {n}')
        if len(sys.argv) > 2:
            out = sys.argv[2] + n
            os.makedirs(os.path.dirname(out), exist_ok=True)
            f.seek(l * 2048)
            with open(out, 'wb') as g:
                left = s
                while left:
                    b = f.read(min(left, 1 << 22))
                    if not b:
                        raise EOFError(n)
                    g.write(b)
                    left -= len(b)


if __name__ == '__main__':
    main()
