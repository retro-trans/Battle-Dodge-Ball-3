"""Proportional Latin font: Fusion Pixel Font 12px (TakWolf, SIL Open Font License; tools/fonts/fusion-pixel,
written by tools/fetch_font.py).

Glyph codes 00-3E are the game's space, 0-9, A-Z and a-z; the kana cells from 3F on receive punctuation.
Every glyph is drawn into its 8x16 cell with the game's dark edge and gets its own width; tools/eboot.py
puts the widths into the program.
"""
import os
import re
import numpy as np

W, H = 512, 512
PIX = 0x100                     # first pixel in member 0x600 (RGBA, linear, 64x32 cells of 8x16)
WHITE = (255, 255, 255, 255)
EDGE = (33, 59, 30, 255)
CLEAR = (198, 183, 154, 0)     # alpha 0: the alpha test drops it, so cells may overlap
OLD_CLEAR_ALPHA = 1
SPACE_W = 5
BASELINE = 12                   # cell row of the lowest pixel of a capital

BASE = ' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
EXTRA = '.,\'"!?-:;()&/+%~=\u2026'
# drawn here: W is 9 pixels wide in the font, a cell has room for 7; the ellipsis is two dots, encode() adds the third
OWN = {'W': (8, 0, 0, ['#..#..#'] * 3 + ['#.#.#.#'] * 4 + ['.#...#.'] * 2), '\u2026': (6, 1, 0, ['#..#'])}
ADVANCE = {'.': 3}              # closer dots: "..." stays short
FIRST_EXTRA = 0x3F
CODE = {c: i for i, c in enumerate(BASE)}
for _i, _c in enumerate(EXTRA):
    CODE[_c] = FIRST_EXTRA + _i
SPECIAL = {'\uff0a': b'\xe0\x0d', '\uff0b': b'\xe0\x0e'}   # leader name / number, filled in by the game
LAST = FIRST_EXTRA + len(EXTRA)


def cells(member):
    a = np.frombuffer(member[PIX:PIX + W * H * 4], np.uint8).reshape(H, W, 4).copy()
    return a


def cell(a, i):
    y, x = i // 64 * 16, i % 64 * 8
    return a[y:y + 16, x:x + 8]


def white(c):
    return (c[..., 3] > 200) & (c[..., :3].min(-1) > 200)


def bdf(path):
    """{character: (advance, left bearing, bottom, bool rows)}"""
    G = {}
    for c in re.findall(r'STARTCHAR.*?ENDCHAR', open(path, encoding='utf-8').read(), re.S):
        w, h, x, y = map(int, re.search(r'BBX (-?\d+) (-?\d+) (-?\d+) (-?\d+)', c).groups())
        rows = c[c.index('BITMAP') + 7:].split('\n')[:h]
        m = [[v == '1' for v in bin(int(r, 16))[2:].zfill(4 * len(r))[:w]] for r in rows]
        G[chr(int(re.search(r'ENCODING (\d+)', c).group(1)))] = (int(re.search(r'DWIDTH (\d+)', c).group(1)), x, y, np.array(m, bool).reshape(h, w))
    return G


FUSION = bdf(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'fusion-pixel', 'latin-12px.bdf'))
for _c, (_a, _x, _y, _r) in OWN.items():
    FUSION[_c] = (_a, _x, _y, np.array([[v == '#' for v in r] for r in _r]))


def length(text):
    return sum(SPACE_W if c == ' ' else ADVANCE.get(c, FUSION[c][0]) for c in text)


def draw(ch):
    """-> (16x8 RGBA cell with the 1-pixel edge, advance). Column 0 is the edge; the next cell covers column 8."""
    adv, x, y, g = FUSION[ch]
    h, w = g.shape
    assert x + w <= 7, ch
    m = np.zeros((18, 12), bool)
    top = 1 + BASELINE + 1 - y - h
    m[top:top + h, 2 + x:2 + x + w] = g
    e = np.zeros_like(m)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            e |= np.roll(np.roll(m, dy, 0), dx, 1)
    out = np.empty((16, 8, 4), np.uint8)
    out[:] = CLEAR
    out[e[1:17, 1:9]] = EDGE
    out[m[1:17, 1:9]] = WHITE
    return out, ADVANCE.get(ch, adv)


def build(member):
    """-> (new member 0x600, widths of codes 0..127)"""
    a = cells(member)
    width = [8] * 128
    width[0] = SPACE_W
    for ch in (BASE + EXTRA)[1:]:
        cell(a, CODE[ch])[:], width[CODE[ch]] = draw(ch)
    a[..., 3][a[..., 3] <= OLD_CLEAR_ALPHA] = 0
    return member[:PIX] + a.tobytes() + member[PIX + W * H * 4:], width


def encode(text):
    out = bytearray()
    for ch in text:
        if ch == '\n':
            out.append(0xFC)
        elif ch == '\u2026':
            out += bytes((CODE[ch], CODE['.']))
        elif ch in SPECIAL:
            out += SPECIAL[ch]
        else:
            out.append(CODE[ch])
    return bytes(out)


def measure(text, width, name=86, number=32):
    """Pixel width of one line; name/number = room for the text the game fills in."""
    w = 0
    for ch in text:
        if ch in SPECIAL:
            w += name if ch == '\uff0a' else number
        elif ch == '\u2026':
            w += width[CODE[ch]] + width[CODE['.']]
        else:
            w += width[CODE[ch]]
    return w


TINY = {'A': '.#. #.# ### #.# #.#', 'C': '.## #.. #.. #.. .##', 'D': '##. #.# #.# #.# ##.', 'E': '### #.. ##. #.. ###',
        'F': '### #.. ##. #.. #..', 'K': '#.# #.# ##. #.# #.#', 'L': '#.. #.. #.. #.. ###', 'N': '#..# ##.# #.## #..# #..#',
        'P': '##. #.# ##. #.. #..', 'S': '.## #.. .#. ..# ##.', 'T': '### .#. .#. .#. .#.', 'X': '#.# #.# .#. #.# #.#', ' ': '. . . . .',
        'B': '##. #.# ##. #.# ##.', 'G': '.## #.. #.# #.# .##', 'H': '#.# #.# ### #.# #.#', 'I': '# # # # #', 'M': '#...# ##.## #.#.# #...# #...#',
        'O': '.#. #.# #.# #.# .#.', 'R': '##. #.# ##. #.# #.#', 'U': '#.# #.# #.# #.# .##', 'V': '#.# #.# #.# #.# .#.', 'Y': '#.# #.# .#. .#. .#.',
        'Z': '### ..# .#. #.. ###', '/': '..# ..# .#. #.. #..', '0': '### #.# #.# #.# ###', '2': '##. ..# .#. #.. ###', '6': '.## #.. ### #.# ###',
        '\u00a9': '.###. #.#.# ##..# #.#.# .###.', ',': '. . . # #', '.': '. . . . #', '-': '... ... ### ... ...'}


def outline(ink):
    """bool ink -> array 0 clear, 1 edge, 2 ink with a 1-pixel edge; grows by 1 pixel per side"""
    m = np.pad(ink, 1)
    e = np.zeros_like(m)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            e |= np.roll(np.roll(m, dy, 0), dx, 1)
    return np.where(m, 2, np.where(e, 1, 0)).astype(np.uint8)


def picture(text, member):
    """Text as 0 clear / 1 edge / 2 ink. "~" in front selects the small capitals."""
    if text.startswith('~'):
        rows = [[] for _ in range(5)]
        for ch in text[1:]:
            for r, bits in enumerate(TINY[ch].split()):
                rows[r] += [c == '#' for c in bits] + [False]
        return outline(np.array(rows))
    global _GLYPHS
    if '_GLYPHS' not in globals():
        new, w = build(member)
        _GLYPHS = cells(new), w
    a, w = _GLYPHS
    n = sum(w[CODE[c]] for c in text)
    ink = np.zeros((14, n + 9), bool)
    x = 0
    for c in text:
        g = white(cell(a, CODE[c]))
        ink[:, x:x + 8] |= g[1:15]
        x += w[CODE[c]]
    xs = np.nonzero(ink.any(0))[0]
    return outline(ink[:, xs[0]:xs[-1] + 1])
