"""Get Fusion Pixel Font (TakWolf, SIL Open Font License) and keep only the letters this project uses.

  python tools/fetch_font.py            needs the internet; writes tools/fonts/fusion-pixel
The small BDF files and licences written here are part of the project, so a build does not need this step."""
import hashlib
import os
import re
import urllib.request
import zipfile

V = '2026.11.10'
URL = 'https://github.com/TakWolf/fusion-pixel-font/releases/download/%s/' % V
SHA = {12: 'a578bd89ef70f7b17dd8208046de12e70925a4fbda7142242c03de6d8334a275', 10: '3ec138be29a4f4ad5869d19360a28cf50f91484a75c282fc8883c0998b8b8c8d'}
OUT = 'tools/fonts/fusion-pixel/'
KEEP = set(range(0x20, 0x7F)) | {0xA9, 0x2026}


def main():
    os.makedirs('work/source/fusion', exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    for px, sha in SHA.items():
        n = 'fusion-pixel-font-%dpx-proportional-bdf-v%s.zip' % (px, V)
        p = 'work/source/fusion/' + n
        if not os.path.exists(p):
            urllib.request.urlretrieve(URL + n, p)
        if hashlib.sha256(open(p, 'rb').read()).hexdigest() != sha:
            raise SystemExit('wrong checksum: ' + p)
        z = zipfile.ZipFile(p)
        s = z.read('fusion-pixel-%dpx-proportional-latin.bdf' % px).decode('utf-8')
        head, rest = s[:s.index('CHARS ')], s[s.index('STARTCHAR'):]
        g = [c for c in re.findall(r'STARTCHAR.*?ENDCHAR\n', rest, re.S) if int(re.search(r'ENCODING (-?\d+)', c).group(1)) in KEEP]
        open(OUT + 'latin-%dpx.bdf' % px, 'w', encoding='utf-8', newline='\n').write(head + 'CHARS %d\n' % len(g) + ''.join(g) + 'ENDFONT\n')
        for m in z.namelist():
            if m.endswith('.txt'):
                t = OUT + ('OFL.txt' if m == 'OFL.txt' else m.split('/')[-2] + '-' + m.split('/')[-1])
                open(t, 'wb').write(z.read(m))
        print(px, 'px', len(g), 'letters')


if __name__ == '__main__':
    main()
