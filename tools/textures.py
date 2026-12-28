"""English versions of the sprite members (def_arc type 7).

Three ways:
  labels  a label found by tools/labels.py gets its text from work/translation/en/labels.json;
          the new picture goes into texture space freed by the old labels, a new quad
          at the end of the object shows it and the quads of the old label shrink to nothing; full textures are made twice as high (GROW)
  rows    a row with button icons is laid out again: "{O} OK  {X} Back"
  paint   text that is part of a panel picture is painted over in place
Larger art (logo, notices, title cards) is in tools/art.py.
"""
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import font as F
import labels as L
from iobj import Iobj

LEFT = {'Shot', 'Footwork', 'Defense', 'Jump', 'Stamina', 'GP Left', 'EXP Won:', 'Wins to title:'}
NUDGE = {'Finish without': 21, 'sharing EXP?': -21}       # two lines of one question, centred in the window
KEYCOL = (0x20D,)               # here the same words stand in centred columns

ICON = {
    0x201: {'L': (224, 112), 'R': (240, 112), 'O': (176, 160), 'X': (176, 144), '+': (176, 112)},
    0x208: {'O': (144, 0), 'X': (144, 16), '+': (160, 16)},
    0x209: {'O': (104, 32), 'X': (152, 32), 'S': (192, 32), '+': (128, 8), 'L': (16, 240), 'R': (32, 240), 'ST': (160, 96, 40)},
    0x20C: {'O': (104, 32), 'X': (152, 32), '+': (128, 8), 'L': (224, 128), 'R': (240, 128), 'ST': (16, 240, 40)},
    0x20D: {'O': (112, 96), 'X': (128, 96), '+': (120, 64), 'L': (192, 112), 'R': (208, 112)},
    0x211: {'O': (112, 32), 'X': (128, 32), '+': (176, 16), 'L': (112, 0), 'R': (128, 0), 'ST': (192, 96, 40)},
}
OKBACK = '{O} OK  {X} Back'
OKBACKSEL = OKBACK + '  {+} Select'
DASH = '- Dash: press a direction twice quickly (D-pad or analog pad)'
HELP1 = ['- Switch infielder: {L}   - Switch outfielder / target: {R}', '- Switch to the targeted character: {L} {R} together',
         '- Pass to outfield: Up, Right or Down + Pass (passes that way)', DASH]
HELP2 = ['- Switch target: {L}', '- Switch pass target / player: {R}', '- Special Shot: {L} {R} together', DASH]
ROWS = {    # member: {object: [(y, text, centre x or None = left at x), ...]}
    0x201: {0: [(250, '{L} Save  {O} OK  {X} Exit  {+} Select  {R} Load')], 1: [(250, OKBACK)], 14: [(250, OKBACK)], 15: [(250, OKBACK)],
            13: [(250, '{O} Use Item  {X} Back  {L} {R} Switch Member')]},
    0x208: {15: [(249, OKBACK)], 21: [(249, '{O} OK  {X} Finish  {+} Select')], 22: [(249, OKBACKSEL)], 23: [(249, OKBACK)]},
    0x209: {0: [(249, '{O} OK  {S} Details  {+} Select')], 1: [(249, '{X} Back  {L} {R} Switch Character')], 4: [(249, OKBACK)],
            7: [(249, '{O} OK  {+} Select')], 9: [(249, OKBACK)], 10: [(249, OKBACK)],
            11: [(249, '{O} OK  {X} Back  {S} Details  {+} Select  {ST} Load Team')], 12: [(249, '{O} OK  {X} Back  {S} Details  {+} Select  {ST} Load Team')]},
    0x20C: {2: [(249, OKBACK)], 7: [(249, OKBACK)], 24: [(249, OKBACK)], 36: [(249, OKBACK)], 9: [(249, '{O} OK  {+} Select  {ST} Finish')],
            10: [(249, '{X} Back  {+} Select/Share  {L} {R} Share All')], 28: [(249, '{O} OK  {ST} Start Match')],
            29: [(249, '{O} Pick  {X} Remove  {ST} Start Match')], 37: [(249, '{O} Pick')], 38: [(249, '{O} Pick  {X} Back  {+} Select')],
            39: [(249, '{O} OK  {+} Select')]},
    0x20D: {4: [(249, '{O} OK  {X} Back to Title  {+} Select')], 5: [(249, OKBACKSEL)], 21: [(249, '{X} Back')],
            22: list(zip((170, 187, 204, 221), HELP1)), 32: list(zip((170, 187, 204, 221), HELP1)),
            23: list(zip((170, 187, 204, 221), HELP2)), 33: list(zip((170, 187, 204, 221), HELP2))},
    0x211: {3: [(249, '{O} OK  {+} Select  {ST} Menu  {L} {R} Skip')], 4: [(249, OKBACKSEL)], 10: [(249, '{O} OK  {ST} Back to Game')]},
}
GROW = (0x201, 0x208, 0x209, 0x20C, 0x211, 0x216, 0x217, 0x695, 0x691, 0x692)     # twice the texture height
HELP_X = 50                     # left edge of the control help lines
PAINT = {   # "<" in front: left edge kept; member: [(u, v, w, h, text)]: text pixels in the box become background, text is centred
    0x202: [(64, 15, 64, 16, '<Shot'), (64, 36, 64, 16, '<Footwork'), (64, 56, 64, 16, '<Defense'), (64, 77, 64, 16, '<Jump'), (64, 99, 64, 16, '<Stamina')],
    0x208: [(12, 6, 56, 24, 'Trade'), (32, 48, 24, 16, 'HP'), (32, 64, 24, 16, 'SP'), (80, 0, 8, 16, ':')],
    0x20B: [(30, 54, 100, 20, 'Continue'), (30, 86, 100, 20, 'Back to Title'), (180, 37, 34, 16, '<OK')],
    0x20C: [(243, 194, 11, 18, '~OF')],
    0x20D: [(8, 254, 32, 12, '~ATTACK'), (46, 254, 36, 12, '~DEFENSE')],
    0x20E: [(96, 8, 24, 16, 'HP'), (96, 24, 24, 16, 'SP'), (120, 8, 8, 16, ':')],
    0x20F: [(40, 40, 124, 18, 'Controls'), (40, 64, 124, 18, 'Back to Game'), (42, 90, 34, 16, '<OK'), (122, 90, 62, 16, '<Resume')],
    0x691: [(16, 0, 56, 96, '-'), (16, 96, 64, 16, '<Prize')],      # '-': see bracket()
}
HS = [112, 48, 120, 80]      # in 0x209
BRACKET = [('Fire Dragons', 53), ('Birth & Diend', 117), ('Octopus', 142), ('Yankees', 157), ('Evil Flames', 213)]      # name, height on screen (its line is at 53, 117, 149, 213)
PAINT[0x692] = PAINT[0x691]
EN = 'work/translation/en/labels.json'
if not os.path.exists(EN):                 # fresh clone
    EN = EN[:-5] + '.en.json'


class Sheet:
    def __init__(self, m, data, font, problems):
        self.m, self.o, self.font, self.P = m, Iobj(data), font, problems
        if m in GROW:
            self.o.grow()
        self.px = self.o.pixels()
        self.pal = self.o.palette()
        self.op = self.pal[:, 3] >= 8
        z = np.nonzero(self.pal[:, 3] == 0)[0]
        self.clear = int(z[0]) if len(z) else int(np.nonzero(~self.op)[0][0])
        self.q = [self.o.quads(i) for i in range(len(self.o.objects()))]
        self.todo = []          # (object, picture key, x, y) and icons
        self.gone = {}          # object -> freed quads
        self.freed = np.zeros(self.px.shape, bool)

    def note(self, s):
        self.P.append('%03x: %s' % (self.m, s))

    def uvbox(self, q):
        u, v = q[:, 0] * self.o.w, q[:, 1] * self.o.h
        return [int(round(t)) for t in (u.min(), v.min(), u.max(), v.max())]

    def free(self, i, ks):
        for k in ks:
            if k in self.gone.setdefault(i, []):
                continue
            self.gone[i].append(k)
            a, b, c, d = self.uvbox(self.q[i][k])
            self.freed[b:d, a:c] = True

    def colours(self, img):
        c = np.bincount(img[self.op[img]].ravel(), minlength=256)
        w = np.array([self.op[i] and self.pal[i, :3].min() > 215 for i in range(256)])
        ink = int(np.argmax(c * w)) if (c * w).any() else int(np.argmax(c * (self.pal[:, 1] > 140)))
        c[ink] = 0
        c[w] = 0
        return ink, int(np.argmax(c))

    def white_dark(self):
        """ink and edge of ordinary text in this texture"""
        d = np.abs(self.pal[:, :3].astype(int) - (33, 59, 0)).sum(1) + 999 * ~self.op
        n = np.bincount(self.px.ravel(), minlength=256)
        w = n * (self.op & (self.pal[:, :3].min(1) > 215))
        e = n * (self.op & (self.pal[:, 0] < 60) & (self.pal[:, 1] < 80) & (self.pal[:, 2] < 50) & (self.pal[:, 1] > 20))
        return int(np.argmax(w)), int(np.argmax(e)) if e.any() else int(np.argmin(d))

    # -- the three ways ------------------------------------------------------
    def labels(self, table):
        for i in range(len(self.q)):
            for g in L.groups(self.o, i, self.px):
                if set(g['quads']) & set(self.gone.get(i, [])):
                    continue
                a, b, c, d = self.uvbox(self.q[i][g['quads'][0]])
                if any(r[0] <= (a + c) // 2 < r[0] + r[2] and r[1] <= (b + d) // 2 < r[1] + r[3] for r in PAINT.get(self.m, [])):
                    continue        # painted in place
                if g['key'] not in table:
                    self.note('object %d: label %s is not in labels.json' % (i, g['key']))
                    continue
                t = table[g['key']]
                if t is None:
                    continue
                self.free(i, g['quads'])
                right = g['ink'][0] + 24
                if t == 'P:':                   # team cards: one tall piece holds the H and the S of both rows
                    tall = [k for k, q in enumerate(self.q[i]) if self.uvbox(q) == HS]
                    self.free(i, tall)
                    t = 'HP:' if any(abs(self.q[i][k][:, 3].min() - g['ink'][1]) < 6 for k in tall) else 'SP:'
                    right = g['ink'][2]
                if t == '-':
                    continue
                ink, edge = self.colours(g['img'])
                if t in ('HP:', 'SP:'):         # blue letters; the old colon was white
                    n = np.bincount(g['img'].ravel(), minlength=256) * (self.op & (self.pal[:, 2] > 200) & (self.pal[:, 0] < 150))
                    ink = int(np.argmax(n))
                a = F.picture(t, self.font)
                x0, y0, x1, y1 = g['ink']
                x = right - a.shape[1] if t in ('HP:', 'SP:') else x0 if t in LEFT and self.m not in KEYCOL else (x0 + x1 - a.shape[1]) // 2 + NUDGE.get(t, 0)
                self.todo.append((i, (t, ink, edge), x, (y0 + y1 - a.shape[0] + 1) // 2))

    def bracket(self):
        """Tournament bracket: each team name (one too long for one line) ending just before its line at x 104."""
        key = self.todo[0][1]
        self.todo = []
        for k, q in enumerate(self.q[0]):
            a, b, c, d = self.uvbox(q)
            if a == 16 and c == 72 and d <= 96:
                self.free(0, [k])
        for t, y in BRACKET:
            h, w = F.picture(t, self.font).shape
            self.todo.append((0, (t,) + key[1:], 98 - w, y - h // 2))

    def credits(self):
        """Names standing side by side: put them on one height and spread them so that they do not touch."""
        rows = {}
        for n, (i, key, x, y) in enumerate(self.todo):
            near = [k for k in rows if k[0] == i and abs(k[1] - y) < 7]
            rows.setdefault(near[0] if near else (i, y), []).append(n)
        level = {}
        for k, ns in rows.items():
            level[k] = round(sum(self.todo[n][3] for n in ns) / len(ns))
        for i in {k[0] for k in rows}:      # a block of names in two columns: the same step from row to row
            ks = sorted((k for k in rows if k[0] == i and len(rows[k]) > 1), key=level.get)
            gaps = [level[b] - level[a] for a, b in zip(ks, ks[1:])]
            if len(gaps) > 1 and 18 <= min(gaps) < max(gaps) <= 28:
                for n, k in enumerate(ks):
                    level[k] = round(level[ks[0]] + n * sum(gaps) / len(gaps)) if n < len(gaps) else level[k]
        for k, ns in rows.items():
            for n in ns:
                self.todo[n] = self.todo[n][:3] + (level[k],)
        for (i, _), ns in rows.items():
            ns.sort(key=lambda n: self.todo[n][2])
            w = [F.picture(self.todo[n][1][0], self.font).shape[1] for n in ns]
            mid = [x for g in L.groups(self.o, i, self.px) for x in g['ink'][::2]]
            mid = (min(mid) + max(mid)) // 2
            if len(ns) == 1:
                x = mid - w[0] // 2
            elif all(self.todo[a][2] + v + 10 <= self.todo[b][2] for a, b, v in zip(ns, ns[1:], w)):
                continue
            else:
                x = mid - (sum(w) + 14 * (len(ns) - 1)) // 2
            for n, v in zip(ns, w):
                t = self.todo[n]
                self.todo[n] = t[:2] + (x, t[3])
                x += v + 14

    def rows(self, table):
        ink, edge = self.white_dark()
        for i, rows in table.items():
            B = [(k, q[:, 2].min(), q[:, 3].min(), q[:, 2].max(), q[:, 3].max()) for k, q in enumerate(self.q[i])]
            for y, text in rows:
                ks = [k for k, x0, y0, x1, y1 in B if y1 - y0 <= 16 and y - 3 <= y0 and y1 <= y + 19]
                self.free(i, ks)
                parts = []
                x = 0
                for t in re.split(r'(\{[^}]+\})', text):
                    if t.startswith('{'):
                        r = ICON[self.m][t[1:-1]]
                        w = r[2] if len(r) > 2 else 16
                        parts.append(('icon', r[0], r[1], w, x))
                        x += w
                        continue
                    if not t.strip():
                        x += 1 if t == ' ' else 0
                        continue
                    x += 2 if t.startswith(' ') else 0
                    words = t.split()
                    while words:        # pieces no wider than the texture
                        n = len(words)
                        while F.picture(' '.join(words[:n]), self.font).shape[1] > self.o.w - 16:
                            n -= 1
                        a = F.picture(' '.join(words[:n]), self.font)
                        parts.append(('text', ' '.join(words[:n]), x))
                        words = words[n:]
                        x += a.shape[1] + (F.SPACE_W - 1 if words else 0)      # a picture has an edge pixel on both sides
                    x += (9 if t.endswith('  ') else F.SPACE_W - 1 if t.endswith(' ') else 0)
                left = HELP_X if len(rows) > 1 else 240 - x // 2
                if left + x > 440 + 30 * (len(rows) == 1):
                    self.note('object %d: row too wide (%d): %s' % (i, x, text))
                for p in parts:
                    if p[0] == 'icon':
                        self.todo.append((i, p[1:4], left + p[4], y))
                    else:
                        self.todo.append((i, (p[1], ink, edge), left + p[2], y))

    def paint(self, table):
        for u, v, w, h, text in table:
            box = self.px[v:v + h, u:u + w]
            at = None
            if text[0] == '<':
                text = text[1:]
                yy, xx = np.nonzero(self.op[box])
                at = int(yy.min() + yy.max() + 1), int(xx.min()) if self.m not in (0x20B, 0x20F) else 0
            ink, edge = self.colours(box) if self.m != 0x20C else self.white_dark()
            bg = np.bincount(box.ravel(), minlength=256)
            bg[[i for i in range(256) if L.text_colour(self.pal[i])]] = 0
            box[:] = int(np.argmax(bg)) if self.op[box].mean() > .75 else self.clear
            a = F.picture(text, self.font)
            if a.shape[0] > h:
                a = a[(a.shape[0] - h) // 2:][:h]
            if a.shape[1] > w:
                self.note('painted text too wide (%d of %d): %s' % (a.shape[1], w, text))
                a = a[:, :w]
            y, x = (h - a.shape[0]) // 2, (w - a.shape[1]) // 2
            if at:
                y, x = (at[0] - a.shape[0] + 1) // 2, at[1]
                y = max(0, min(y, h - a.shape[0]))
            t = box[y:y + a.shape[0], x:x + a.shape[1]]
            t[a == 1] = edge
            t[a == 2] = ink

    # -- put the pictures into the texture -----------------------------------
    def finish(self):
        used = np.zeros(self.px.shape, bool)
        for i, qs in enumerate(self.q):
            for k, q in enumerate(qs):
                if k not in self.gone.get(i, []):
                    a, b, c, d = self.uvbox(q)
                    used[max(b, 0):d, max(a, 0):c] = True
        for r in ICON.get(self.m, {}).values():
            used[r[1]:r[1] + 16, r[0]:r[0] + (r[2] if len(r) > 2 else 16)] = True
        self.px[self.freed & ~used] = self.clear
        free = ~used & ~self.op[self.px]
        self.at = {}
        pics = {t[1] for t in self.todo if isinstance(t[1][0], str)}
        for key in sorted(pics, key=lambda p: (-F.picture(p[0], self.font).size, p)):
            a = F.picture(key[0], self.font)
            h, w = a.shape
            s = np.pad(np.cumsum(np.cumsum(free.astype(np.int32), 0), 1), ((1, 0), (1, 0)))
            H, W = h + 2, w + 2
            n = s[H:, W:] - s[:-H, W:] - s[H:, :-W] + s[:-H, :-W]
            pos = np.argwhere(n == H * W)
            if not len(pos):
                self.note('no room in the texture for "%s"' % key[0])
                continue
            y, x = pos[0]
            free[y:y + H, x:x + W] = False
            t = self.px[y + 1:y + 1 + h, x + 1:x + 1 + w]
            t[a == 1] = key[2]
            t[a == 2] = key[1]
            self.at[key] = (int(x) + 1, int(y) + 1, w, h)
        for i, ks in self.gone.items():
            for k in ks:
                self.q[i][k][:, :4] = self.q[i][k][0, :4]      # no area: not drawn
        for i, key, x, y in self.todo:
            if isinstance(key[0], str):
                if key not in self.at:
                    continue
                u, v, w, h = self.at[key]
            else:
                u, v, w, h = key + (16,)
            W, H = self.o.w, self.o.h
            q = self.q[i][-1].copy()        # new quads go last, so they are drawn over the panels
            self.q[i] = np.concatenate([self.q[i], q[None]])
            q = self.q[i][-1]
            q[:, :4] = [((u + w) / W, (v + h) / H, x + w, y + h), ((u + w) / W, v / H, x + w, y),
                        (u / W, v / H, x, y), (u / W, (v + h) / H, x, y + h)]
        self.o.set_all_quads(self.q)
        self.o.set_pixels(self.px)
        self.o.set_palette(self.pal)
        return self.o.bytes()


LABELLED = (0x201, 0x202, 0x208, 0x209, 0x20B, 0x20C, 0x20D, 0x20F, 0x211, 0x101, 0x203, 0x205, 0x206, 0x216, 0x217, 0x218,
            0x695, 0x691, 0x692)


NUMBERS = {0x207: (16, 16, 5), 0x2A1: (8, 8, 2)}      # x, y, rows of 0-9: panels (white, four steps to the chosen colour); match HP (white, low)


def digits(data, x0, y0, rows):
    o = Iobj(data)
    px, pal = o.pixels(), o.palette()
    clear = int(np.nonzero(pal[:, 3] < 8)[0][0])
    for row in range(rows):
        for n in range(10):
            c = px[y0 + 16 * row:y0 + 16 + 16 * row, x0 + 8 * n:x0 + 8 + 8 * n]
            k = [i for i in np.argsort(-np.bincount(c.ravel(), minlength=256)) if pal[i, 3] >= 8 and (c == i).any()]
            ink = next(i for i in k if pal[i, :3].min() > 215)
            edge = next(i for i in k if pal[i, :3].min() <= 215)
            g = F.white(F.draw(str(n))[0])[1:15]
            xs = np.nonzero(g.any(0))[0]
            a = F.outline(g[:, xs[0]:xs[-1] + 1])
            c[:] = clear
            t = c[:, (8 - a.shape[1]) // 2:][:, :a.shape[1]]
            t[a == 1] = edge
            t[a == 2] = ink
    o.set_pixels(px)
    return o.bytes()


def build(old, problems, only=None):
    table = json.load(open(EN, encoding='utf-8'))
    out = {m: digits(old[m], *a) for m, a in NUMBERS.items() if not only or m in only}
    for m in LABELLED + (0x20E,):       # 0x20E (VS screen): painted only
        if only and m not in only:
            continue
        s = Sheet(m, old[m], old[0x600], problems)
        s.rows(ROWS.get(m, {}))
        if m in LABELLED:
            s.labels(table)
        if m in (0x216, 0x217, 0x218):
            s.credits()
        if m in (0x691, 0x692):
            s.bracket()
        s.paint([r for r in PAINT.get(m, []) if r[4] != '-'])
        out[m] = s.finish()
    try:
        import art
    except ImportError:
        problems.append('no art module')
    else:
        out.update(art.build(old, problems, only))
    return out
