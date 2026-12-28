"""Translation coverage, counted from the source and the translation files (no Japanese is printed).
  python tools/coverage.py            markdown table"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
import pngs
import script
import textures

NAMES = {0x610: 'Short names', 0x611: 'Shop texts', 0x612: 'Story opening', 0x622: 'Special shot lines', 0x623: 'Full names',
         0x624: 'Super Battle League opening', 0x625: 'Super Battle League endings', 0x626: 'Super Battle League match talk', 0x627: 'Map signs and help'}


def main():
    jp = json.load(open('work/source/text/script.json', encoding='utf-8'))
    en = script.load_en()
    rows = {}
    for k, s in jp.items():
        m = int(k.split(':')[0], 16)
        n = 'Developer tests (kept)' if m in script.DEBUG else NAMES.get(m, 'Story scenes' if 0x613 <= m <= 0x621 else 'Match and system texts')
        r = rows.setdefault(n, [0, 0, 0])
        r[0] += 1
        if m not in script.DEBUG:
            blank = not script.CODES.sub('', s).strip()
            r[1] += k in en and any(x.strip() for x in en[k])
            r[2] += blank and k not in en
    lab = json.load(open(textures.EN, encoding='utf-8'))
    print('| Text | Records | In English | No text | Kept |\n| --- | ---: | ---: | ---: | ---: |')
    t = [0] * 4
    for n, (a, b, c) in rows.items():
        x = (a, b, c, a - b - c)
        t = [p + q for p, q in zip(t, x)]
        print('| %s | %d | %d | %d | %d |' % ((n,) + x))
    e = len(build.eboot_strings())
    print('| Program strings (saving, system messages, team and planet names) | %d | %d | 0 | 0 |' % (e, e))
    nl = sum(v is None for v in lab.values())
    print('| Picture labels in 19 sprite members | %d | %d | 0 | %d |' % (len(lab), len(lab) - nl, nl))
    print('| PNG files (icons, backgrounds) | %d | %d | 0 | 0 |' % (len(pngs.FILES), len(pngs.FILES)))
    print('| **Script total** | **%d** | **%d** | **%d** | **%d** |' % tuple(t))


if __name__ == '__main__':
    main()
