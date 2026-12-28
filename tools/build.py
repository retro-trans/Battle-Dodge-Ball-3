"""Build the English files and image from the verified source.

  python tools/build.py ISO_IN ISO_OUT [--allow-missing] [--reuse]

--reuse (test builds only): write into an existing ISO_OUT of the right size instead of copying ISO_IN first.

Image layout: the size stays the same. EBOOT.BIN, PARAM.SFO and def_arc.irlst are replaced in
place. def_arc.irarc grows, so it moves to the start of the unused filler file z_noise00.bin,
whose record is moved behind it and shortened. The old def_arc.irarc sectors stay as they were.
"""
import hashlib
import json
import os
import pickle
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eboot
import font as F
import irarc
import isols
import script
import textblk as T

SRC = 'work/source/'
EN = 'work/translation/en/'
D = '/PSP_GAME/USRDIR/DAT/'


def eboot_strings():
    out = {}
    if not os.path.exists(EN + 'eboot.txt'):    # fresh clone
        return {int(k, 16): v for k, v in json.load(open(EN + 'eboot.en.json', encoding='utf-8')).items()}
    for line in open(EN + 'eboot.txt', encoding='utf-8'):
        if line.startswith('#') or not line.strip():
            continue
        o, s = line.rstrip('\n').split(' ', 1)
        out[int(o, 16)] = s.replace('\\n', '\n')
    return out


def build_eboot(widths):
    d = bytearray(open(SRC + 'eboot/EBOOT.dec.bin', 'rb').read())
    n = len(d)
    st = eboot_strings()
    cap = eboot.slot(d, eboot.TABLE_SLOT)[1] + 1
    end = eboot.TABLE_SLOT + len(st[eboot.TABLE_SLOT].encode()) + 1
    eboot.put_strings(d, st)
    assert end + 128 <= eboot.TABLE_SLOT + cap, 'no room for the width table'
    eboot.patch_code(d, widths, end)
    assert len(d) == n
    return bytes(d)


def build_sfo(d):
    """Replace the TITLE value; its field length stays."""
    d = bytearray(d)
    kt, dt, n = struct.unpack_from('<3I', d, 8)
    for i in range(n):
        ko, fmt, ln, mx, do = struct.unpack_from('<HHIII', d, 20 + 16 * i)
        k = d[kt + ko:d.index(b'\0', kt + ko)].decode()
        if k == 'TITLE':
            b = b'Battle Dodge Ball 3\0'
            assert len(b) <= mx
            d[dt + do:dt + do + mx] = b.ljust(mx, b'\0')
            struct.pack_into('<I', d, 20 + 16 * i + 4, len(b))
    return bytes(d)


def cached(textures, old, problems):
    """Redrawn textures, kept in work/cache until their source, labels or tools change."""
    h = hashlib.sha256()
    here = os.path.dirname(os.path.abspath(__file__))
    for p in [os.path.join(here, n) for n in ('textures.py', 'art.py', 'labels.py', 'font.py', 'iobj.py', 'pngs.py', 'fonts/fusion-pixel/latin-12px.bdf', 'fonts/fusion-pixel/latin-10px.bdf')] + [SRC + 'def_arc.irarc', textures.EN]:
        h.update(open(p, 'rb').read())
    path = 'work/cache/textures-%s.pkl' % h.hexdigest()[:16]
    if os.path.exists(path):
        new, png, notes = pickle.load(open(path, 'rb'))
    else:
        notes = []
        new = textures.build(old, notes)
        import pngs
        png = pngs.build()
        os.makedirs('work/cache', exist_ok=True)
        for n in os.listdir('work/cache'):
            if n.startswith('textures-') and n.endswith('.pkl'):
                os.remove('work/cache/' + n)
        pickle.dump((new, png, notes), open(path, 'wb'))
    problems += notes
    return new, png


def build_archive(problems):
    E = script.members()
    fm, widths = F.build([e[4] for e in E if e[0] == 0x600][0])
    new = {0x600: fm}
    old = {e[0]: e[4] for e in E}
    for m, strs in script.translated(widths, problems).items():
        cnt = len(T.strings(T.text_block(old[m]))[0])
        if cnt == len(strs):
            new[m] = T.replace_text(old[m], strs)
        else:
            problems.append('%x: %d of %d strings, member left in Japanese' % (m, len(strs), cnt))
    try:
        import textures
        tex, png = cached(textures, old, problems)
        new.update(tex)
    except ImportError:
        problems.append('no texture module')
    arc, lst = irarc.write([(e[0], e[3], new.get(e[0], e[4])) for e in E])
    return arc, lst, widths, png


def set_record(f, pos, lba, size):
    f.seek(pos + 2)
    f.write(struct.pack('<I', lba) + struct.pack('>I', lba) + struct.pack('<I', size) + struct.pack('>I', size))


def write_iso(src, dst, files, arc, reuse=False):
    """files: {path: bytes} replaced in place; arc goes to the filler file."""
    f, L = isols.files(src)
    f.close()
    at = {p: (l, s, r) for p, l, s, r in L}
    starts = sorted(l for _, l, _, _ in L)
    size = os.path.getsize(src)
    if not (reuse and os.path.exists(dst) and os.path.getsize(dst) == size):
        shutil.copyfile(src, dst)
    with open(dst, 'r+b') as g:
        for p, b in files.items():
            l, s, r = at[p]
            nxt = min(x for x in starts if x > l)
            assert l * 2048 + len(b) <= nxt * 2048, p + ' does not fit'
            g.seek(l * 2048)
            g.write(b + bytes(-len(b) % 2048))
            set_record(g, r, l, len(b))
        l, s, r = at[D + 'z_noise00.bin']
        used = (len(arc) + 2047) // 2048
        assert used * 2048 < s
        g.seek(l * 2048)
        g.write(arc + bytes(-len(arc) % 2048))
        set_record(g, at[D + 'def_arc.irarc'][2], l, len(arc))
        set_record(g, r, l + used, s - used * 2048)
    assert os.path.getsize(dst) == size


def main():
    P = []
    arc, lst, widths, png = build_archive(P)
    print('\n'.join(P))
    if P and '--allow-missing' not in sys.argv:
        raise SystemExit('not built: %d problems' % len(P))
    files = {'/PSP_GAME/SYSDIR/EBOOT.BIN': build_eboot(widths),
             '/PSP_GAME/PARAM.SFO': build_sfo(open(SRC + 'PARAM.SFO', 'rb').read()),
             D + 'def_arc.irlst': lst, **png}
    write_iso(sys.argv[1], sys.argv[2], files, arc, '--reuse' in sys.argv)
    print('wrote', sys.argv[2], 'archive', len(arc))


if __name__ == '__main__':
    main()
