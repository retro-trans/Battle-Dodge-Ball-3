"""The seven PNG files of the disc (menu icon and background, save icons): logo, mode name and
rights lines in English.  python tools/pngs.py DIR writes them out for a look."""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import art
import script
import uiview
from iobj import Iobj

ROM = '/PSP_GAME/USRDIR/DAT/rom/'
# path: (copy in work/source/png, logo place x, y, w, h)
FILES = {'/PSP_GAME/ICON0.PNG': ('game_icon', 0, 10, 142, 48), '/PSP_GAME/PIC1.PNG': ('game_back', 186, 221, 138, 46),
         ROM + 'ICON.png': ('save_system', 0, 0, 142, 48), ROM + 'ICON0.PNG': ('save_league', 0, 0, 142, 48),
         ROM + 'ICON1.PNG': ('save_story', 0, 0, 142, 48), ROM + 'NEW.PNG': ('save_new', 0, 10, 142, 48),
         ROM + 'PIC1.PNG': ('save_back', 186, 221, 138, 46)}
RIGHTS = ('\u00a9ISHIMORI PRO/TV ASAHI/ADK/TOEI', '\u00a9ISHIMORI PRO/TOEI', '\u00a9SOTSU/SUNRISE', '\u00a9TSUBURAYA PRO', '\u00a92006 TSUBURAYA PRO/CBC')


def rights(a):
    x0, y0, x1, y1 = 328, 221, 480, 272
    box = a[y0:y1, x0:x1].astype(float)
    text = box[..., 0] > 26
    for _ in range(2):
        text = text | np.roll(text, 1, 0) | np.roll(text, -1, 0) | np.roll(text, 1, 1) | np.roll(text, -1, 1)
    for row, t in zip(box, text):
        good = np.nonzero(~t)[0]
        ref = good if len(good) > 1 else None
        for c in range(3):
            row[t, c] = np.interp(np.nonzero(t)[0], ref, row[ref, c]) if ref is not None else (0, 8, 88)[c]
    box = box.astype(np.uint8)
    f = art.ttf('arialbd.ttf', 8)
    for n, t in enumerate(RIGHTS):
        art.blend(box, 2, 2 + round(9.6 * n), t, f, (235, 238, 255))
    a[y0:y1, x0:x1] = box


def story_name(a, sheet):
    """TRUE DODGEBALL/KING LEGEND in the capitals of the title menu, white on black."""
    # new ground: the gradient and the court line from the unlettered rows and the league icon's layout
    x0, x1 = 24, 120
    y0, y1 = 56, 76
    for y in range(y0, y1):
        l, r = a[y, x0 - 1].astype(float), a[y, x1].astype(float)
        k = np.linspace(0, 1, x1 - x0)[:, None]
        a[y, x0:x1] = l + (r - l) * k
    g, clear = sheet
    for t, y in (('TRUE DODGEBALL', 45), ('KING LEGEND', 62)):
        w = sum(5 if c == ' ' else 9 for c in t) - 1
        x = 72 - w // 2
        for c in t:
            if c != ' ':
                m = g[c][:17]
                ink = m == 2
                body = m > 0
                z = a[y:y + 17, x:x + m.shape[1]]
                z[body[:z.shape[0]]] = (0, 0, 0)
                z[ink[:z.shape[0]]] = (255, 255, 255)
            x += 5 if c == ' ' else 9


def capitals(new200):
    """Letters of the redrawn title texture as 0 clear, 1 edge, 2 ink."""
    p = art.Pic(new200)
    out = {}
    places = dict(art.LETTERS)
    for c, (x, y) in places.items():
        out[c] = p.px[y:y + 17, x:x + 8]
    out['I'] = p.px[33:50, 48:54]
    line = 'TRUE DODGEBALL KING LEGEND'
    x = 81
    for c in line:                                     # K was added there
        if c == 'K':
            out['K'] = p.px[24:41, x:x + 8]
        x += 5 if c == ' ' else (7 if c == 'I' else 9)
    white = p.pal[..., :3].astype(int).sum(1) > 700
    return {c: np.where(p.op[v], np.where(white[v], 2, 1), 0) for c, v in out.items()}


def build():
    old = [e[4] for e in script.members() if e[0] == 0x200][0]
    new = art.title(old)
    logo = uiview.render(Iobj(new), 0, (0, 0, 0, 0))
    logo = logo.crop(logo.getbbox())
    out = {}
    for path, (name, x, y, w, h) in FILES.items():
        src = open('work/source/png/%s.png' % name, 'rb').read()
        im = Image.open(io.BytesIO(src)).convert('RGBA')
        if name == 'save_story':
            a = np.array(im.convert('RGB'))
            story_name(a, (capitals(new), 0))
            im = Image.fromarray(a).convert('RGBA')
        im.alpha_composite(logo.resize((w, h), Image.LANCZOS), (x, y))
        a = np.array(im.convert('RGB'))
        if 'back' in name:
            rights(a)
        b = io.BytesIO()
        Image.fromarray(a).save(b, 'PNG', optimize=True)
        out[path] = b.getvalue()
    return out


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    for p, b in build().items():
        open(os.path.join(sys.argv[1], FILES[p][0] + '.png'), 'wb').write(b)
        print(FILES[p][0], len(b))
