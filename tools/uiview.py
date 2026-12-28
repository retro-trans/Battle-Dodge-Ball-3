"""Look at sprite members: how screens are put together from texture pieces.

  python tools/uiview.py list 201 [object ...]        quads as text: uv box -> xy box
  python tools/uiview.py draw out.png 201 [object ...] [--en] [--scale 2]
draw shows each object put together, with its number. --en uses the translated texture.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import irarc
from iobj import Iobj

SRC = 'work/source/'


def load(ids, en=False):
    _, _, E = irarc.read(SRC + 'def_arc.irarc', SRC + 'def_arc.irlst')
    old = {e[0]: e[4] for e in E}
    if en:
        import textures
        P = []
        old.update(textures.build(old, P, ids))
        print('\n'.join(P))
    return {i: Iobj(old[i]) for i in ids}


def boxes(o, i):
    """[(u0, v0, u1, v1, x0, y0, x1, y1, flags)] in pixels; flags: h/v = mirrored"""
    out = []
    for q in o.quads(i):
        u = q[:, 0] * o.w
        v = q[:, 1] * o.h
        x, y = q[:, 2], q[:, 3]
        a, b = int(np.argmin(x + y * 4096)), int(np.argmax(x + y * 4096))
        out.append((u[a], v[a], u[b], v[b], x[a], y[a], x[b], y[b]))
    return out


def fmt(v):
    return '%g' % round(float(v), 2)


def render(o, i, bg=(90, 90, 140, 255)):
    B = boxes(o, i)
    x0 = min(min(b[4], b[6]) for b in B)
    y0 = min(min(b[5], b[7]) for b in B)
    x1 = max(max(b[4], b[6]) for b in B)
    y1 = max(max(b[5], b[7]) for b in B)
    W, H = int(np.ceil(x1 - x0)) + 1, int(np.ceil(y1 - y0)) + 1
    if W > 1200 or H > 900:
        return None
    im = Image.new('RGBA', (max(W, 1), max(H, 1)), bg)
    t = o.image()
    for b in B:
        u0, u1 = sorted((b[0], b[2]))
        v0, v1 = sorted((b[1], b[3]))
        w, h = int(round(abs(b[6] - b[4]))), int(round(abs(b[7] - b[5])))
        if w < 1 or h < 1 or u1 - u0 < .5 or v1 - v0 < .5:
            continue
        p = t.crop((int(round(u0)), int(round(v0)), int(round(u1)), int(round(v1))))
        if b[0] > b[2]:
            p = p.transpose(Image.FLIP_LEFT_RIGHT)
        if b[1] > b[3]:
            p = p.transpose(Image.FLIP_TOP_BOTTOM)
        p = p.resize((w, h), Image.NEAREST)
        im.alpha_composite(p, (int(round(min(b[4], b[6]) - x0)), int(round(min(b[5], b[7]) - y0))))
    return im


def main():
    a = sys.argv[1:]
    en = '--en' in a
    sc = 1
    if '--scale' in a:
        k = a.index('--scale')
        sc = int(a[k + 1])
        del a[k:k + 2]
    a = [x for x in a if x != '--en']
    if a[0] == 'list':
        m = int(a[1], 16)
        o = load([m], en)[m]
        for i in ([int(x) for x in a[2:]] or range(len(o.objects()))):
            print('object', i, o.objects()[i][1:])
            for k, b in enumerate(boxes(o, i)):
                print('  %3d  uv %s,%s-%s,%s  xy %s,%s-%s,%s' % ((k,) + tuple(fmt(v) for v in b)))
        return
    m = int(a[2], 16)
    o = load([m], en)[m]
    ims = []
    for i in ([int(x) for x in a[3:]] or range(len(o.objects()))):
        im = render(o, i) if o.objects()[i][1] else None
        if im:
            ims.append((i, im))
    # shelf packing
    x = y = h = 0
    pos = []
    W = 760
    for i, im in ims:
        w = max(im.size[0], 24)
        if x and x + w > W:
            x, y, h = 0, y + h + 4, 0
        pos.append((x, y))
        x += w + 6
        h = max(h, im.size[1] + 11)
    out = Image.new('RGBA', (max(W, max(p[0] + im.size[0] for p, (_, im) in zip(pos, ims))), y + h), (30, 30, 30, 255))
    dr = ImageDraw.Draw(out)
    for (px, py), (i, im) in zip(pos, ims):
        dr.text((px, py - 1), str(i), fill=(255, 255, 0))
        out.paste(im, (px, py + 11))
    out.resize((out.size[0] * sc, out.size[1] * sc), Image.NEAREST).convert('RGB').save(a[1])
    print(len(ims), 'objects', out.size)


if __name__ == '__main__':
    main()
