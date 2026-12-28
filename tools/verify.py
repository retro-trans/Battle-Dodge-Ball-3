"""Re-extract a built image and compare it with the clean source and the translation.

  python tools/verify.py SOURCE.iso BUILT.iso [docs/verify_report.json]

Checks: every byte of the image outside the replaced files; archive table and bounds; members that
must not change; each text record (expected English, control codes, glyphs, pixel widths with the
width table read back from the built program); Japanese left in text, program strings and labels;
program changes only at the known patch places; the PNG files and the title.
"""
import collections
import io
import json
import os
import re
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B
import eboot
import font as F
import isols
import pngs
import script
import textblk as T
import textures

JP = re.compile('[\u3040-\u30fa\u30fc-\u30ff\u3400-\u9fff\uff66-\uff9f]')
R = collections.OrderedDict()
BAD = []


def check(name, ok, info=''):
    R[name] = {'ok': bool(ok), 'info': info}
    print('%-4s %s %s' % ('ok' if ok else 'BAD', name, info))
    if not ok:
        BAD.append(name)


def grab(f, e):
    f.seek(e[0] * 2048)
    return f.read(e[1])


def main(src, dst):
    fa, La = isols.files(src)
    fb, Lb = isols.files(dst)
    A = {p: (l, s, r) for p, l, s, r in La}
    N = {p: (l, s, r) for p, l, s, r in Lb}
    check('same size and file list', os.path.getsize(src) == os.path.getsize(dst) and list(A) == list(N))
    arc, lst, noise = B.D + 'def_arc.irarc', B.D + 'def_arc.irlst', B.D + 'z_noise00.bin'
    repl = ['/PSP_GAME/SYSDIR/EBOOT.BIN', '/PSP_GAME/PARAM.SFO', lst] + list(pngs.FILES)

    # 1. the image outside the replaced files
    allow = [(A[p][0] * 2048, (A[p][0] + -(-max(A[p][1], N[p][1]) // 2048)) * 2048) for p in repl]
    gap = 0
    for p in repl:                              # a file that grew may only take blank space behind it
        a, b = (A[p][0] * 2048 + -(-x[p][1] // 2048) * 2048 for x in (A, N))
        if b > a:
            fa.seek(a)
            gap += any(fa.read(b - a))
    check('files grow only into blank space', not gap)
    allow.append((N[arc][0] * 2048, (N[arc][0] + -(-N[arc][1] // 2048)) * 2048))
    allow += [(A[p][2] + 2, A[p][2] + 18) for p in repl + [arc, noise]]          # their directory records
    allow.sort()
    n, p, bad = os.path.getsize(src), 0, 0
    while p < n:
        e = min(p + (8 << 20), n)
        for q, r in allow:
            if q <= p < r:
                p = e = r
                break
            if p < q < e:
                e = q
        if e > p:
            fa.seek(p)
            fb.seek(p)
            bad += fa.read(e - p) != fb.read(e - p)
            p = e
    check('image outside the replaced files identical', bad == 0, '%d bytes may differ' % sum(b - a for a, b in allow))
    # files must not overlap; the filler file only lost its start
    ext = sorted((l, l + -(-s // 2048), q) for q, (l, s, _) in N.items() if s)
    check('no overlapping files', all(a[1] <= b[0] or a[0] == b[0] for a, b in zip(ext, ext[1:])))
    check('filler file ends where it did', N[noise][0] * 2048 + N[noise][1] == A[noise][0] * 2048 + A[noise][1])

    # 2. archive
    _, _, Ea = script.irarc.read(B.SRC + 'def_arc.irarc', B.SRC + 'def_arc.irlst')
    a, l = grab(fb, N[arc]), grab(fb, N[lst])
    cnt, = struct.unpack_from('<I', l)
    Eb = [struct.unpack_from('<4I', l, 4 + 16 * i) for i in range(cnt)]
    check('archive table', [(e[0], e[3]) for e in Ea] == [(e[0], e[3]) for e in Eb] and len(l) == A[lst][1]
          and all(o + s <= len(a) and o % 4 == 0 for _, o, s, _ in Eb), '%d members, %d bytes' % (cnt, len(a)))
    new = {i: a[o:o + s] for i, o, s, _ in Eb}
    old = {e[0]: e[4] for e in Ea}
    changed = {i for i in old if old[i] != new[i]}

    # 3. program
    d0 = open(B.SRC + 'eboot/EBOOT.dec.bin', 'rb').read()
    d1 = grab(fb, N['/PSP_GAME/SYSDIR/EBOOT.BIN'])
    st = B.eboot_strings()
    spots = [(eboot.off(v), eboot.off(v) + 4) for v, _, _ in eboot.WORDS]
    spots += [(eboot.off(v), eboot.off(w) + 4) for v, w, _ in eboot.SITES] + [(eboot.off(eboot.HELPER), eboot.off(eboot.HELPER_LAST) + 4)]
    spots += [(o, o + eboot.slot(d0, o)[1] + 1) for o in st]
    m = np.frombuffer(d0, np.uint8) != np.frombuffer(d1, np.uint8) if len(d0) == len(d1) else np.ones(1, bool)
    nd = int(m.sum())
    for x, y in spots:
        m = m.copy()
        m[x:y] = False
    check('program changed only at the patch places', not m.any(), '%d bytes changed, %d strings' % (nd, len(st)))
    check('program strings', all(eboot.slot(d1, o)[0].decode() == s for o, s in st.items() if o != eboot.TABLE_SLOT))
    fmt = lambda b: re.findall(rb'%[-0-9.]*[a-zA-Z]', b)
    check('program strings: format marks', all(fmt(eboot.slot(d0, o)[0]) == fmt(s.encode()) for o, s in st.items()))
    left = [m.start() for m in re.finditer(rb'(?:\xe3[\x81-\x83][\x80-\xbf]|[\xe4-\xe9][\x80-\xbf][\x80-\xbf]){2,}', d1[0x10c000:0x130000])]
    check('no Japanese in the program', not left, str([hex(x + 0x10c000) for x in left]) if left else '')
    e = eboot.TABLE_SLOT + len(st[eboot.TABLE_SLOT].encode()) + 1
    width = list(d1[e:e + 128])
    fm, w0 = F.build(old[0x600])
    check('font and width table', new[0x600] == fm and width == w0)

    # 4. text records
    jp = json.load(open(B.SRC + 'text/script.json', encoding='utf-8'))
    exp = script.translated(width, [])

    def codes(s):
        """Codes page by page; a page cut in two repeats its codes, so equal neighbours count once."""
        o = []
        for g in s.split('{FD}'):
            c = re.findall(r'\{[0-9A-F ]+\}', g)
            if o and c == o[-1] + ['{FF}']:         # the stop mark stays on the last part
                o[-1] = c
            elif not o or o[-1] != c:
                o.append(c)
        return o

    ok_codes = set(F.CODE.values())
    G = T.charmap(old[0x600])
    st_ = collections.Counter()
    wrong, tags, glyph, wide, rest, kept = [], [], [], [], [], []
    for i in old:
        if T.text_block(old[i]) is None or 0 != [e[3] for e in Ea if e[0] == i][0]:
            continue
        strs = T.strings(T.text_block(new[i]))[0]
        # other blocks of the member stay
        blocks = lambda b: [(k, b[o:o + s]) for k, _, o, s in T.sections(b) if k != 0x0D]
        if blocks(old[i]) != blocks(new[i]):
            wrong.append('%x: scene steps' % i)
        if i in script.DEBUG:
            kept.append('%x' % i)
            st_['records of developer tests (kept)'] += len(strs)
            if old[i] != new[i]:
                wrong.append('%x: changed' % i)
            continue
        for k, b in enumerate(strs):
            key = '%x:%d' % (i, k)
            src_, st_['records'] = jp[key], st_['records'] + 1
            if b != exp[i][k]:
                wrong.append(key)
            t = T.decode(b, G)
            if codes(t) != codes(src_) or t.count('{FD}') < src_.count('{FD}'):
                tags.append(key)
            raw = re.sub(r'\{[0-9A-F ]+\}', '', t)
            st_['records with text'] += bool(raw.strip())
            # walk the raw bytes: glyphs and line widths
            x = j = 0
            while j < len(b):
                c = b[j]
                if c < 0xE0:
                    x += width[c] if c < 128 else 8
                    if c not in ok_codes:
                        (rest if JP.search(G[c]) else glyph).append(key)
                    j += 1
                elif c < 0xF0:
                    if bytes(b[j:j + 2]) not in F.SPECIAL.values():
                        rest.append(key)
                    x += 86 if b[j + 1] == 0x0D else 32
                    j += 2
                else:
                    if c in (0xFC, 0xFD, 0xFE):
                        if x > (script.LIMITS.get(i, (script.NARR,))[0]):
                            wide.append((key, x))
                        x = 0
                    j += 1 + T.PARAMS.get(c, 0)
    check('text records as translated', not wrong, '%s %s' % (dict(st_), wrong[:5]))
    check('control codes kept', not tags, str(tags[:9]))
    check('glyphs', not glyph and not rest, 'outside the font %s, Japanese %s' % (glyph[:5], rest[:5]))
    check('line widths', not wide, str(wide[:5]))

    # 5. textures
    tex = changed - {0x600} - set(exp)
    want = set(textures.build.__globals__['LABELLED'])
    import art
    check('changed picture members', want <= tex, '%d: %s' % (len(tex), ' '.join('%x' % i for i in sorted(tex))))
    same = [i for i in tex if len(new[i]) != len(old[i])]
    R['picture members with a new size'] = {'ok': True, 'info': ' '.join('%x(%+d)' % (i, len(new[i]) - len(old[i])) for i in sorted(same))}
    lab = json.load(open(textures.EN, encoding='utf-8'))
    check('no Japanese in the label table', not JP.search(json.dumps(lab, ensure_ascii=False)), '%d labels' % len(lab))
    # 6. PNG files and title
    ok = True
    for p in pngs.FILES:
        x, y = Image.open(io.BytesIO(grab(fa, A[p]))), Image.open(io.BytesIO(grab(fb, N[p])))
        y.load()
        ok &= x.size == y.size and x.mode == y.mode
    check('PNG files: size and mode', ok)
    s = grab(fb, N['/PSP_GAME/PARAM.SFO'])
    check('title', b'Battle Dodge Ball 3\0' in s and b'ULJS00468\0' in s)
    if len(sys.argv) > 3:
        json.dump({'checks': R, 'failed': BAD}, open(sys.argv[3], 'w', encoding='utf-8', newline='\n'), indent=1)
    print('FAILED: %s' % BAD if BAD else 'all checks passed')
    sys.exit(bool(BAD))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
