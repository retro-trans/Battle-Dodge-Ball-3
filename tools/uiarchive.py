"""Write work/ui: for every translated sprite member a sheet of its objects in English and a JSON
list of its labels (id, English, object, box on the 480x272 screen, texture rectangles).

  python tools/uiarchive.py"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labels
import textures
import uiview

OUT = 'work/ui/'
NOTE = {0x101: 'yes / no window', 0x201: 'shop', 0x202: 'growth (EXP) panel', 0x203: 'character names, party', 0x205: 'league team names',
        0x206: 'character names, match and lists', 0x208: 'trade / recruit', 0x209: 'team and character select, load team',
        0x20B: 'defeat, Continue', 0x20C: 'share EXP, member check', 0x20D: 'key config', 0x20F: 'pause', 0x211: 'stage select',
        0x216: 'staff roll 1', 0x217: 'staff roll 2', 0x218: 'staff roll 3', 0x691: 'tournament bracket',
        0x692: 'tournament bracket, progress', 0x695: 'planet name signs'}


def main():
    table = json.load(open(textures.EN, encoding='utf-8'))
    total = 0
    for m, o in uiview.load(list(textures.LABELLED)).items():
        rows = []
        px = o.pixels()
        for i in range(len(o.objects())):
            B = uiview.boxes(o, i)
            for g in labels.groups(o, i, px):
                e = table.get(g['key'])
                if e is None:
                    continue
                x0, y0, x1, y1 = g['ink']
                rows.append({'id': g['key'], 'english': e, 'object': i, 'x': x0, 'y': y0, 'width': x1 - x0, 'height': y1 - y0,
                             'texture': [[int(round(v)) for v in B[k][:4]] for k in g['quads']]})
        total += len(rows)
        json.dump({'member': '%03x' % m, 'screen': NOTE.get(m, ''), 'space': 'x, y as drawn by the object (480x272 screen); texture: u0 v0 u1 v1 of the ORIGINAL texture',
                   'labels': rows}, open(OUT + '%03x.json' % m, 'w', encoding='utf-8', newline='\n'), indent=1)
        subprocess.run([sys.executable, 'tools/uiview.py', 'draw', OUT + '%03x.png' % m, '%x' % m, '--en'], check=True, stdout=subprocess.DEVNULL)
    print(total, 'label places in', len(textures.LABELLED), 'members')


if __name__ == '__main__':
    main()
