"""Find the text labels inside sprite objects.

A label is a run of touching quads on one row whose pixels use only text colours. Equal
pictures are one label wherever they occur, so each is translated once
(work/translation/en/labels.json: key -> English, "" = keep).

  python tools/labels.py sheet out.png 201 202 ...    numbered sheet of the unique labels
"""
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uiview


def text_colour(c):
    r, g, b, a = (int(v) for v in c)
    if a < 8:
        return False
    if min(r, g, b) > 215:                          # white
        return True
    if (r, g, b) in ((33, 59, 30),) or (r < 60 and g < 80 and b < 50):      # dark edge
        return True
    return r < 110 and g > 140 and b > 140          # cyan of a chosen entry


def quad_index(o, i, px=None):
    """Per quad: (index patch as drawn, x, y) or None"""
    px = o.pixels() if px is None else px
    out = []
    for b in uiview.boxes(o, i):
        u0, v0, u1, v1, x0, y0, x1, y1 = b
        w, h = int(round(abs(x1 - x0))), int(round(abs(y1 - y0)))
        p = px[int(round(min(v0, v1))):int(round(max(v0, v1))), int(round(min(u0, u1))):int(round(max(u0, u1)))]
        if w < 1 or h < 1 or p.shape != (h, w):
            out.append(None)
            continue
        if u0 > u1:
            p = p[:, ::-1]
        if v0 > v1:
            p = p[::-1]
        out.append((p, int(round(min(x0, x1))), int(round(min(y0, y1)))))
    return out


def groups(o, i, px=None, gap=1, maxh=24):
    """[{'quads': [k], 'box': (x0, y0, x1, y1), 'img': index array, 'key': hash}] in drawing order"""
    pal = o.palette()
    op = pal[:, 3] >= 8
    ok = np.array([text_colour(c) for c in pal])
    Q = quad_index(o, i, px)
    items = []
    for k, q in enumerate(Q):
        if q is None:
            continue
        p, x, y = q
        s = op[p]
        if not s.any() or s.all() or not ok[p[s]].all() or p.shape[0] > maxh:
            continue
        items.append([k, x, y, x + p.shape[1], y + p.shape[0], p])
    G = []
    for it in items:
        hit = [g for g in G if any(min(it[4], m[4]) - max(it[2], m[2]) >= 6 and it[1] <= m[3] + gap and m[1] <= it[3] + gap for m in g)]
        new = [it] + [m for g in hit for m in g]
        G = [g for g in G if g not in hit] + [new]
    clear = int(np.nonzero(~op)[0][0]) if (~op).any() else 0
    out = []
    for g in G:
        x0, y0 = min(m[1] for m in g), min(m[2] for m in g)
        x1, y1 = max(m[3] for m in g), max(m[4] for m in g)
        im = np.full((y1 - y0, x1 - x0), clear, np.uint8)
        for _, x, y, xe, ye, p in sorted(g):
            s = op[p]
            im[y - y0:ye - y0, x - x0:xe - x0][s] = p[s]
        s = op[im]
        ys, xs = np.nonzero(s)
        ink = (x0 + int(xs.min()), y0 + int(ys.min()), x0 + int(xs.max()) + 1, y0 + int(ys.max()) + 1)
        cut = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        rgba = pal[cut]
        rgba[rgba[..., 3] < 8] = 0
        out.append({'quads': sorted(m[0] for m in g), 'box': (x0, y0, x1, y1), 'ink': ink, 'img': cut,
                    'key': hashlib.md5(bytes(str(cut.shape), 'ascii') + rgba.tobytes()).hexdigest()[:10]})
    return sorted(out, key=lambda g: (g['ink'][1], g['ink'][0]))


def unique(ids):
    """{key: (picture, [(member, object)])}"""
    U = {}
    for m, o in uiview.load(ids).items():
        px = o.pixels()
        pal = o.palette()
        for i in range(len(o.objects())):
            for g in groups(o, i, px):
                if g['key'] not in U:
                    U[g['key']] = (Image.fromarray(pal[g['img']], 'RGBA'), [])
                U[g['key']][1].append((m, i))
    return U


if __name__ == '__main__':
    U = unique([int(x, 16) for x in sys.argv[3:]])
    x = y = h = 0
    W = 760
    pos = []
    for k, (im, w) in U.items():
        ww = im.size[0] + 26
        if x and x + ww > W:
            x, y, h = 0, y + h + 3, 0
        pos.append((x, y))
        x += ww + 6
        h = max(h, im.size[1], 11)
    out = Image.new('RGB', (W, y + h), (90, 90, 140))
    d = ImageDraw.Draw(out)
    for n, ((k, (im, w)), (x, y)) in enumerate(zip(U.items(), pos)):
        d.text((x, y), str(n), fill=(255, 255, 0))
        out.paste(im, (x + 24, y), im)
    out.resize((W * 2, (y + h) * 2), Image.NEAREST).save(sys.argv[2])
    json.dump([[k, w[:3], im.size] for k, (im, w) in U.items()], open(sys.argv[2] + '.json', 'w'))
    print(len(U), 'labels')
