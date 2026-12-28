"""Script records.

  python tools/script.py extract      work/source -> work/source/text/script.json (Japanese, not committed)
  python tools/script.py check        coverage, codes, glyphs, pixel widths, line counts

A record is one string, key "member:index" (hex member id). It is cut into pages at {FD}; each
page is lead codes + text + tail codes. Translations (work/translation/en/*.txt) give only the
page texts:
  @614:2            key
  First page        lines are wrapped to the window; "|" forces a line break
  --                next page
A page that needs more lines than its window has is cut into several pages automatically.
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import font as F
import irarc
import textblk as T

SRC = 'work/source/'
DEBUG = {0x54, 0x57, 0x58, 0x59, 0x5A, 0x5B}    # test texts of the developers, no scene uses them
CODES = re.compile(r'(?:\{[0-9A-F ]+\})')
PAGE = re.compile(r'^((?:\{[0-9A-F ]+\})*)(.*?)((?:\{[0-9A-F ]+\}|\n)*)$', re.S)

SPEECH, NARR = 268, 344         # window widths in pixels
LINES = 3
# members that are lists, not conversations: (pixels, lines)
LIMITS = {0x610: (180, 1), 0x611: (262, 2), 0x623: (150, 1), 0x622: (268, 2), 0x627: (268, 3)}


def members():
    _, _, E = irarc.read(SRC + 'def_arc.irarc', SRC + 'def_arc.irlst')
    return E


def pages(s):
    """-> ([(lead, text, tail)], end codes)"""
    parts = re.split(r'(?<=\{FD\})', s)
    end = ''
    if not CODES.sub('', parts[-1]).strip('\n'):
        end = parts.pop()
    return [PAGE.match(p).groups() for p in parts], end


def extract():
    E = members()
    G = T.charmap([e[4] for e in E if e[0] == 0x600][0])
    out = {}
    for e in E:
        if e[3] != 0 or T.text_block(e[4]) is None:
            continue
        for i, b in enumerate(T.strings(T.text_block(e[4]))[0]):
            out['%x:%d' % (e[0], i)] = T.decode(b, G)
    os.makedirs(SRC + 'text', exist_ok=True)
    json.dump(out, open(SRC + 'text/script.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(out), 'records')


def load_en():
    en = {}
    for n in ('lists', 'story', 'battle'):
        p = 'work/translation/en/%s.txt' % n
        if not os.path.exists(p):               # fresh clone: only the copies written by strip_jp.py
            en.update(json.load(open(p[:-4] + '.en.json', encoding='utf-8')))
            continue
        key = None
        for line in open(p, encoding='utf-8'):
            line = line.rstrip('\n')
            if line.startswith('#'):
                continue
            if line.startswith('@'):
                for key in [line[1:].split()[0]]:
                    assert key not in en, 'twice: ' + key
                    en[key] = ['']
            elif line == '--':
                en[key].append('')
            elif line.strip():
                en[key][-1] = (en[key][-1] + ' ' + line.strip()).strip()
    # "=614:0" as the only text: same as that record
    for k, v in en.items():
        if len(v) == 1 and v[0].startswith('='):
            en[k] = en[v[0][1:]]
    return en


def wrap(text, width, limit):
    lines = []
    for para in text.split('|'):
        cur = ''
        for w in para.split():
            t = (cur + ' ' + w).strip()
            if cur and F.measure(t, width) > limit:
                lines.append(cur)
                cur = w
            else:
                cur = t
        lines.append(cur)
    return lines


def balance(text, width, limit, short=60):
    """wrap(), but no stub such as "I?" alone on the last line: break earlier if that keeps the line count."""
    lines = wrap(text, width, limit)
    if '|' in text or len(lines) < 2:
        return lines
    for px in range(limit, limit // 2, -4):
        new = wrap(text, width, px)
        if len(new) != len(lines):
            break
        if F.measure(new[-1], width) >= short:
            return new
    return lines


def limit_for(key, lead):
    m = int(key.split(':')[0], 16)
    if m in LIMITS:
        return LIMITS[m]
    return (SPEECH, 2) if 'F3 0' in lead else (NARR, LINES)


def split_page(t, width, px, n):
    """Cut a text that needs more than n lines into several pages, at sentence ends if possible."""
    if len(wrap(t, width, px)) <= n:
        return [t]
    best = None
    for pat, cost in ((r'(?<=[.!?\u2026"])[ |]', 0), (r'(?<=[,:;])[ |]|(?<=\.\.\.)[ |]?', 1)):
        for m in re.finditer(pat, t):
            l, r = t[:m.start()].strip(), t[m.end():].strip()
            if re.search(r'\b(Mr|V|vs)\.$', l) or not r or len(wrap(l, width, px)) > n:
                continue
            k = len(split_page(r, width, px, n))
            score = (k, cost, abs(len(l) - len(r)) if k == 1 else -len(l))
            if best is None or score < best[0]:
                best = (score, l, r)
        if best:
            break
    if best is None:
        return [t]
    return [best[1]] + split_page(best[2], width, px, n)


def build_string(key, jp, en, width, problems=None, splits=None):
    """English record -> raw bytes in the game's encoding. One English page per source page."""
    pg, end = pages(jp)
    out = bytearray()
    note = problems.append if problems is not None else (lambda x: None)
    if len(en) != len(pg):
        note('%s: %d pages, source has %d' % (key, len(en), len(pg)))
    for i, (lead, text, tail) in enumerate(pg):
        t = en[i] if i < len(en) else ''
        px, n = limit_for(key, lead)
        if t.count('\uff0a') > 1:
            note('%s page %d: the leader name works once per page' % (key, i + 1))
        for c in '\uff0a\uff0b':
            if (c in text) != (c in t):
                note('%s page %d: mark %s differs from the source' % (key, i + 1, 'name' if c == '\uff0a' else 'number'))
        if bool(text.strip()) != bool(t.strip()):
            note('%s page %d: empty on one side' % (key, i + 1))
        parts = split_page(t, width, px, n) if int(key.split(':')[0], 16) not in LIMITS else [t]
        if len(parts) > 1 and splits is not None:
            splits.append((key, i + 1, parts))
        for j, part in enumerate(parts):
            lines = (wrap if int(key.split(':')[0], 16) in LIMITS else balance)(part, width, px)
            if len(lines) > n:
                note('%s page %d: %d lines (%d)' % (key, i + 1, len(lines), n))
            for l in lines:
                if F.measure(l, width) > px:
                    note('%s page %d: %d px (%d): %s' % (key, i + 1, F.measure(l, width), px, l))
            z = tail if j == len(parts) - 1 else '\n{FD}'
            out += raw(lead + '\n'.join(lines) + z)
    return bytes(out + raw(end))


def raw(s):
    return b''.join(bytes.fromhex(t[1:-1]) if t[0] == '{' else F.encode(t) for t in re.findall(r'\{[0-9A-F ]+\}|[^{]+', s))


def translated(width, problems, splits=None):
    """-> {member id: [raw strings]}; members without a translation are left out."""
    jp = json.load(open(SRC + 'text/script.json', encoding='utf-8'))
    en = load_en()
    out = {}
    for k in en:
        if k not in jp:
            problems.append('unknown key ' + k)
    for k, s in jp.items():
        m, i = k.split(':')
        m = int(m, 16)
        if m in DEBUG:
            continue
        if k not in en:
            if CODES.sub('', s).strip():
                problems.append('missing ' + k)
                continue
            b = raw(s)
        else:
            b = build_string(k, s, en[k], width, problems, splits)
        out.setdefault(m, []).append(b)
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'extract':
        extract()
    else:
        w = F.build([e[4] for e in members() if e[0] == 0x600][0])[1]
        P = []
        Q = []
        t = translated(w, P, Q)
        if '--splits' in sys.argv:
            print('\n'.join('%s p%d: %s' % (k, i, ' // '.join(v)) for k, i, v in Q))
        print('\n'.join(P))
        print(sum(map(len, t.values())), 'records built,', len(P), 'problems')
