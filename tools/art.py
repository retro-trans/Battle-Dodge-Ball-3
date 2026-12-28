"""Larger pictures with text: title logo and menu, notices, title cards. Same way of working as
tools/textures.py: draw over the Japanese text with colours of the picture's own palette."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import font as F
from iobj import Iobj

FONTS = os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts')
BLACK = (35, 24, 21)


def ttf(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


class Pic:
    def __init__(self, data):
        self.o = Iobj(data)
        self.px = self.o.pixels()
        self.pal = self.o.palette()
        self.op = self.pal[:, 3] >= 8

    def nearest(self, rgb):
        """RGB array -> palette numbers of the closest opaque colours"""
        a = np.asarray(rgb, np.int32).reshape(-1, 3)
        u, back = np.unique(a, axis=0, return_inverse=True)
        d = ((u[:, None] - self.pal[None, :, :3].astype(np.int32)) ** 2).sum(2) + ~self.op * 10 ** 6
        return d.argmin(1)[back.reshape(-1)].reshape(np.asarray(rgb).shape[:-1]).astype(np.uint8)

    def rgb(self, x, y, w, h):
        return self.pal[self.px[y:y + h, x:x + w]][..., :3].copy()

    def done(self):
        self.o.set_pixels(self.px)
        return self.o.bytes()


def blend(rgb, x, y, text, font, colour, outline=None, width=1, shear=0.0, size=None):
    """Draw text into an RGB array; colour is a tuple or a function of the row fraction (0 top .. 1 bottom)."""
    H, W = rgb.shape[:2]
    SS = 4
    f = font.font_variant(size=font.size * SS)
    l, t, r, b = f.getbbox(text)
    m = Image.new('L', (r - l + 8, b - t + 8))
    ImageDraw.Draw(m).text((4 - l, 4 - t), text, font=f, fill=255)
    if size:                                        # fit into a box of w x h
        m = m.crop((4, 4, 4 + r - l, 4 + b - t)).resize((size[0] * SS, size[1] * SS), Image.LANCZOS)
    if shear:
        w, h = m.size
        d = int(h * shear)
        m = m.transform((w + d, h), Image.AFFINE, (1, shear, -d, 0, 1, 0), Image.BICUBIC)
    full = Image.new('L', (W * SS, H * SS))
    full.paste(m, (int(x * SS), int(y * SS)))
    a = np.asarray(full.resize((W, H), Image.BOX)).astype(float) / 255
    if outline is not None:
        o = a.copy()
        for dy in range(-width, width + 1):
            for dx in range(-width, width + 1):
                o = np.maximum(o, np.roll(np.roll(a, dy, 0), dx, 1))
        rgb[:] = (rgb * (1 - o[..., None]) + np.array(outline) * o[..., None]).astype(rgb.dtype)
    if callable(colour):
        rows = (np.arange(H) - y) / (m.size[1] / SS)
        c = np.array([colour(min(max(v, 0), 1)) for v in rows], float)[:, None, :]
    else:
        c = np.array(colour, float)
    rgb[:] = (rgb * (1 - a[..., None]) + c * a[..., None]).astype(rgb.dtype)
    return m.size[0] / SS


def ramp(stops):
    def f(v):
        for (a, c), (b, d) in zip(stops, stops[1:]):
            if v <= b:
                k = (v - a) / max(b - a, 1e-6)
                return [p + (q - p) * k for p, q in zip(c, d)]
        return stops[-1][1]
    return f


GOLD = ramp([(0, (255, 236, 110)), (.28, (240, 190, 20)), (.44, (150, 95, 30)), (.5, (255, 246, 215)), (.62, (255, 224, 70)), (.8, (225, 160, 20)), (1, (140, 80, 40))])


def pixel(rgb, x, y, text, colour, outline=None, scale=1, glyphs=F.FUSION):
    """Fusion Pixel text on an RGB array; y = top of the capitals."""
    g = np.zeros((14, sum(glyphs[c][0] for c in text) + 9), bool)
    n = 1
    for c in text:
        adv, bx, by, m = glyphs[c]
        g[11 - by - m.shape[0]:11 - by, n + bx:n + bx + m.shape[1]] |= m
        n += F.SPACE_W if c == ' ' else F.ADVANCE.get(c, adv)
    a = np.kron(F.outline(g), np.ones((scale, scale), np.uint8))
    x, y = x - 2 * scale, y - 3 * scale
    y0, x0 = max(0, -y), max(0, -x)
    t = rgb[max(y, 0):y + a.shape[0], max(x, 0):x + a.shape[1]]
    a = a[y0:y0 + t.shape[0], x0:x0 + t.shape[1]]
    if outline is not None:
        t[a == 1] = outline
    t[a == 2] = colour


def polymask(w, h, pts):
    m = Image.new('1', (w, h))
    ImageDraw.Draw(m).polygon(pts, fill=1)
    return np.asarray(m)


def skewed(rgb, words, x0, x1, top0, top1, bot0, bot1, colour, fontname, shear):
    """One line of text whose top and bottom edge run between (x0) and (x1): letters are drawn one by one."""
    f = ttf(fontname, 40)
    n = [f.getlength(c) if c != ' ' else 9 for c in words]
    k = (x1 - x0) / sum(n)
    x = x0
    pos = []
    for c, w in zip(words, n):
        pos.append((c, x, w * k))
        x += w * k
    for layer in (0, 1):
        for c, x, w in pos:
            if c == ' ':
                continue
            t = (x - x0) / (x1 - x0)
            y0, y1 = top0 + (top1 - top0) * t, bot0 + (bot1 - bot0) * t
            a = dict(size=(max(int(round(w - 1)), 2), int(round(y1 - y0))), shear=shear)
            if layer == 0:
                blend(rgb, x, y0, c, f, BLACK, outline=BLACK, width=2, **a)
            else:
                blend(rgb, x, y0, c, f, colour, **a)


# --- 200: title -------------------------------------------------------------------------------
K = ['##..##', '##..##', '##..##', '##..##', '##.##.', '####..', '####..', '####..', '##.##.', '##..##', '##..##', '##..##', '##..##']
LETTERS = {'G': (4, 7), 'A': (13, 7), 'S': (45, 7), 'T': (80, 7), 'R': (71, 7), 'E': (198, 231), 'P': (9, 207), 'U': (18, 207), 'H': (36, 207),
           'B': (106, 207), 'O': (142, 207), 'N': (151, 207), 'L': (156, 257), 'D': (183, 257)}


def title(old):
    p = Pic(old)
    # menu lines from the game's own capitals, K added
    white, orange, dark = (int(p.nearest(np.array([[c]]))[0, 0]) for c in ((255, 255, 255), (240, 145, 50), (33, 25, 16)))
    glyph = {c: p.px[y:y + 17, x:x + 8].copy() for c, (x, y) in LETTERS.items()}
    clear = int(np.nonzero(~p.op)[0][0])
    ink = np.pad(np.array([[v == '#' for v in r] for r in K]), ((1, 3), (1, 1)))
    body = ink.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            body |= np.roll(np.roll(ink, dy, 0), dx, 1)
    k = np.full((17, 8), clear, np.uint8)
    k[(np.roll(body, 1, 0) | np.roll(body, 2, 0))] = dark
    k[body] = orange
    k[ink] = white
    glyph['K'] = k
    glyph['I'] = p.px[33:50, 48:54].copy()

    def line(t):
        cols = []
        for c in t:
            cols.append(np.full((17, 5), clear, np.uint8) if c == ' ' else np.pad(glyph[c], ((0, 0), (0, 1)), constant_values=clear))
        return np.concatenate(cols, 1)[:, :-1]

    p.px[224:272, 8:120] = clear
    p.px[272:296, 32:96] = clear
    q = p.o.quads(3)
    W, H = p.o.w, p.o.h
    for n, (t, y) in enumerate((('TRUE DODGEBALL KING LEGEND', 161), ('SUPER BATTLE LEAGUE', 182), ('TRAINING', 203))):
        a = line(t)
        h, w = a.shape
        u, v = ((81, 24), (90, 1), (110, 286))[n]       # unused places of the texture
        assert not p.op[p.px[v:v + h, u:u + w]].any(), t
        p.px[v:v + h, u:u + w] = a
        x = 240 - w // 2
        # quad order in the object: third line first
        k = {0: 2, 1: 1, 2: 0}[n]
        y += 5
        q[k][:, :4] = [((u + w) / W, (v + h) / H, x + w, y + h), ((u + w) / W, v / H, x + w, y), (u / W, v / H, x, y), (u / W, (v + h) / H, x, y + h)]
    p.o.set_quads(3, q)
    q = p.o.quads(5)                        # the two balls: further apart for the longer lines
    for k in range(2):
        q[k][:, 2] += -44 if q[k][:, 2].mean() < 90 else 44
    p.o.set_quads(5, q)
    # rights line: two rows of small capitals
    strip = np.concatenate([p.px[304:344, 8:264], p.px[160:200, 8:240]], 1)
    teal = int(np.bincount(strip[12:32].ravel(), minlength=256).argmax())
    bg = np.bincount(strip[11:13, 20:460].ravel(), minlength=256).argmax()
    strip[12:32, 4:484] = int(bg)
    for y, t in ((13, '~\u00a9ISHIMORI PRO/TV ASAHI/ADK/TOEI  \u00a9ISHIMORI PRO/TOEI  \u00a9SOTSU/SUNRISE'), (23, '~\u00a9TSUBURAYA PRO  \u00a92006 TSUBURAYA PRO/CBC')):
        a = F.picture(t, None)
        x = (488 - a.shape[1]) // 2
        s = strip[y:y + a.shape[0], x:x + a.shape[1]]
        s[a == 1] = dark
        s[a == 2] = white
    p.px[304:344, 8:264] = strip[:, :256]
    p.px[160:200, 8:240] = strip[:, 256:]
    # logo
    c = np.zeros((168, 480, 3), np.uint8)
    idx = np.full((168, 480), clear, np.uint8)
    idx[52:156, 0:304] = p.px[56:160, 0:304]
    idx[4:164, 304:480] = p.px[8:168, 304:480]
    off = 4                                  # picture y of the outline below
    pts = [(98, 275), (175, 245), (180, 215), (240, 212), (345, 226), (465, 228), (480, 252), (640, 243), (860, 220), (985, 226), (1020, 246),
           (988, 340), (935, 372), (690, 402), (430, 412), (60, 408)]
    m = polymask(480, 168, [(x / 3, y / 3 + off) for x, y in pts]) & p.op[idx]
    c[:] = p.pal[idx][..., :3]
    c[m] = BLACK
    skewed(c, 'BATTLE DODGE BALL', 28, 326, 91, 80, 137, 121, GOLD, 'impact.ttf', 0.28)
    new = p.nearest(c)
    keep = ~p.op[idx]
    lit = (np.abs(c.astype(int) - p.pal[idx][..., :3]).sum(2) > 0)
    idx = np.where(lit & ~keep, new, idx)
    p.px[56:160, 0:304] = idx[52:156, 0:304]
    p.px[8:168, 304:480] = idx[4:164, 304:480]
    return p.done()


# --- 11c: notice and anniversary logo ---------------------------------------------------------
NOTICE = [('Distributing game software over the Internet without', 0), ('permission from the rights holders is an', 0),
          ('illegal act under Article 113 (1) of the Copyright Act.', 1), ('In addition, under the revised Copyright Act,', 0),
          ('since January 2010 it is also illegal to download', 0), ('software that you know was distributed illegally.', 0),
          ('This is not permitted as copying for private use.', 0), ('Thank you for your understanding and cooperation.', 0)]


def notice(old):
    p = Pic(old)
    panel = (238, 238, 238)                 # the white panel behind; the text's own ground is transparent
    clear = int(np.nonzero(~p.op)[0][0])

    def put(x, y, c):
        h, w = c.shape[:2]
        n = p.nearest(c)
        n[(c == panel).all(2)] = clear
        p.px[y:y + h, x:x + w] = n

    c = np.zeros((192, 344, 3), np.uint8)
    c[:] = panel
    for n, (t, red) in enumerate(NOTICE):
        pixel(c, 2, 6 + 24 * n, t, (212, 50, 20) if red else (95, 95, 95))
    put(16, 0, c)
    c = np.zeros((24, 64, 3), np.uint8)
    c[:] = panel
    small = F.bdf(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'fusion-pixel', 'latin-10px.bdf'))
    pixel(c, 3, 1, 'Notice', (212, 50, 20), scale=2, glyphs=small)      # the 12px size does not fit twice as large
    put(432, 0, c)
    # anniversary logo, object 5: uv 8,360
    x, y, w, h = 8, 360, 232, 120
    idx = p.px[y:y + h, x:x + w].copy()
    c = p.rgb(x, y, w, h)
    m = polymask(w, h, [(a / 4, b / 4) for a, b in ((22, 355), (76, 262), (175, 250), (210, 180), (440, 180), (472, 200), (432, 255), (480, 282), (412, 355))]) & p.op[idx]
    c[m] = BLACK
    g = ramp([(0, (255, 235, 110)), (.5, (245, 190, 20)), (.55, (255, 246, 215)), (1, (215, 150, 20))])
    skewed(c, 'BATTLE', 42, 109, 47, 47, 62, 62, g, 'impact.ttf', 0.4)
    skewed(c, 'DODGE BALL', 8, 100, 69, 69, 88, 88, g, 'impact.ttf', 0.4)
    ch = np.abs(c.astype(int) - p.pal[idx][..., :3]).sum(2) > 0
    p.px[y:y + h, x:x + w] = np.where(ch & p.op[idx], p.nearest(c), idx)
    return p.done()


# --- 68c-690, 693: cards, 219/21a: spare credit pages, 51: end screen --------------------------
def card(old, n):
    p = Pic(old)
    x, y, w, h = 16 + 134, 16 + 58, 216, 58
    c = p.rgb(x, y, w, h)
    c[:] = p.pal[p.px[y - 4, x + w // 2]][:3]
    g = ramp([(0, (255, 255, 250)), (.5, (255, 240, 150)), (1, (255, 150, 140))])
    f = ttf('timesbd.ttf', 18)
    blend(c, 3, 12, 'True Dodgeball King Legend', f, g, size=(208, 18))
    blend(c, 90, 38, 'Title %d' % n, ttf('timesbd.ttf', 14), (255, 255, 255))
    p.px[y:y + h, x:x + w] = p.nearest(c)
    return p.done()


def league_card(old):
    p = Pic(old)
    x, y, w, h = 16 + 120, 16 + 124, 240, 19
    c = p.rgb(x, y, w, h).astype(int)
    grey = np.array(p.pal[p.px[y + h - 1, x - 30]][:3], int)
    bad = (c.sum(2) < 372)
    for d in ((0, 1), (0, -1), (1, 1), (1, -1)):
        bad = bad | np.roll(bad, d[1], d[0])
    c[bad & (c.max(2) - c.min(2) < 25)] = grey
    bad = bad & (c.max(2) - c.min(2) >= 25)
    for _ in range(12):                       # fill the old letters from their surroundings
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            r, b = np.roll(c, d, ax), np.roll(bad, d, ax)
            t = bad & ~b
            c[t] = r[t]
            bad = bad & ~t
    c = c.astype(np.uint8)
    blend(c, 36, 4, 'd19: Super Battle League OP', ttf('arialbd.ttf', 12), (0, 0, 0))
    p.px[y:y + h, x:x + w] = p.nearest(c)
    return p.done()


def spare_credits(old, first, font):
    p = Pic(old)
    white = int(p.nearest(np.array([[(255, 255, 255)]]))[0, 0])
    dark = int(p.nearest(np.array([[(33, 59, 0)]]))[0, 0])
    clear = int(np.nonzero(~p.op)[0][0])
    for n in range(5):
        y = 304 + 16 * n
        b = p.px[y:y + 16, 16:100]
        b[:] = clear
        a = F.picture('Credits %dP' % (first + n), font)
        t = b[:a.shape[0], :a.shape[1]]
        t[a == 1] = dark
        t[a == 2] = white
    return p.done()


def end_screen(old):
    p = Pic(old)
    for x, y, w, h, rows in ((176, 288, 224, 40, ('Leave this stage and', 'go back to stage select?')), (216, 368, 264, 40, ('Go back to the title screen?', '(Unsaved data will be lost)'))):
        c = p.rgb(x, y, w, h)
        c[:] = p.pal[np.bincount(p.px[y:y + h, x:x + w].ravel(), minlength=256).argmax()][:3]
        for n, t in enumerate(rows):
            pixel(c, (w - F.length(t)) // 2, 6 + 18 * n, t, (255, 255, 255), outline=(0, 0, 0))
        p.px[y:y + h, x:x + w] = p.nearest(c)
    for x, y, w, t in ((176, 344, 32, 'Yes'), (176, 328, 32, 'Yes'), (208, 344, 48, 'No'), (208, 328, 48, 'No')):
        lit = y == 328
        c = p.rgb(x, y, w, 16)
        old_ink = c.reshape(-1, 3)
        # rows of the bar behind the word come from its left edge
        c[:] = c[:, :1]
        pixel(c, (w - F.length(t)) // 2, 4, t, (255, 255, 255) if lit else (150, 60, 130), outline=(0, 0, 0))
        p.px[y:y + 16, x:x + w] = p.nearest(c)
    return p.done()


# --- 100, 122, 681: small lettering inside other pictures --------------------------------------
def put_text(p, x, y, text, font, ink, edge=None):
    a = F.picture(text, font)
    t = p.px[y:y + a.shape[0], x:x + a.shape[1]]
    if edge is not None:
        t[a == 1] = edge
    t[a == 2] = ink


def pass_marker(old):
    p = Pic(old)
    white, black = (int(p.nearest(np.array([[c]]))[0, 0]) for c in ((255, 255, 255), (0, 0, 0)))
    for x, y in ((61, 18), (477, 218)):               # frame of 27 x 15, first copy is never drawn
        box = p.px[y + 2:y + 13, x + 2:x + 25]
        blue = [int(v) for v in np.unique(box) if p.pal[v][2] > 200 and p.pal[v][0] < 60]
        box[:] = max(blue, key=lambda v: (box == v).sum())
        ring = p.px[y + 1:y + 14, x + 1:x + 26]
        cyan = [int(v) for v in np.unique(ring) if p.pal[v][2] > 200 and 100 < p.pal[v][1] < 230 and p.pal[v][0] < 100 and v != box[0, 0]]
        if cyan:                                      # ends of the old letters on the inner frame
            ring[p.pal[ring][..., :3].astype(int).sum(2) < 200] = cyan[0]
        a = F.picture('~PASS', None)
        put_text(p, x + (27 - a.shape[1]) // 2 + 1, y + (15 - a.shape[0]) // 2, '~PASS', None, white, black)
    return p.done()


def spare_yes_no(old, font):
    p = Pic(old)
    clear = int(np.nonzero(~p.op)[0][0])
    for y in (1, 17):
        t = p.px[y:y + 14, 39:92]
        v = [int(i) for i in np.unique(t) if p.op[i]]
        v.sort(key=lambda i: int(p.pal[i][:3].astype(int).sum()))
        t[:] = clear
        put_text(p, 40, y, 'Yes  No', font, v[-1], v[0])
    return p.done()


def news_board(old):
    p = Pic(old)
    red = int(p.nearest(np.array([[(235, 60, 80)]]))[0, 0])
    x, y, w, h = 111, 54, 25, 13
    t = p.px[y:y + h, x:x + w]
    for row in t:                                     # streaks behind: take the lightest colours of the row
        c = p.pal[row][:, :3].astype(int)
        good = c[:, 1] > 160
        fill = row[good][0] if good.any() else p.px[y - 2, x]
        row[~good] = fill
    put_text(p, x - 1, y, '~DODGE', None, red)
    put_text(p, x + 1, y + 6, '~BALL', None, red)
    return p.done()


def build(old, problems, only=None):
    jobs = {0x200: lambda d: title(d), 0x11C: lambda d: notice(d), 0x693: lambda d: league_card(d), 0x51: lambda d: end_screen(d),
            0x219: lambda d: spare_credits(d, 18, old[0x600]), 0x21A: lambda d: spare_credits(d, 23, old[0x600])}
    jobs[0x100] = pass_marker
    jobs[0x122] = lambda d: spare_yes_no(d, old[0x600])
    jobs[0x681] = news_board
    for n in range(5):
        jobs[0x68C + n] = lambda d, n=n: card(d, n + 1)
    return {m: f(old[m]) for m, f in jobs.items() if not only or m in only}
