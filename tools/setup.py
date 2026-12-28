"""Prepare work/source from your own disc image (first step of a build).

  python tools/setup.py "Battle Dodgeball 3 (Japan) [PSP].iso"

The decrypted program cannot be made by this script. Start the original game once in PPSSPP with
Settings > Tools > Developer tools > "Dump decrypted EBOOT.BIN on game boot" switched on, then copy
memstick/PSP/SYSTEM/DUMP/ULJS00468_EBOOT.BIN to work/source/eboot/EBOOT.dec.bin.
"""
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isols

SHA1 = '4bccac1d1cb4a2d67d41380183f45a97452ba2b1'
SHA1_EBOOT = '9c88ca5e9a7783168ef6f60393b9d44520393fd9'
D = '/PSP_GAME/USRDIR/DAT/'


def sha1(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def main(iso):
    if sha1(iso) != SHA1:
        raise SystemExit('this is not the supported disc image (see docs/source_image.md)')
    f, L = isols.files(iso)
    at = {p: (l, s) for p, l, s, _ in L}
    import pngs                                             # after the check: it needs nothing from work/source yet
    want = {D + 'def_arc.irarc': 'def_arc.irarc', D + 'def_arc.irlst': 'def_arc.irlst', D + 'install.bin': 'install.bin',
            '/PSP_GAME/PARAM.SFO': 'PARAM.SFO', **{p: 'png/%s.png' % v[0] for p, v in pngs.FILES.items()}}
    for p, n in want.items():
        n = 'work/source/' + n
        os.makedirs(os.path.dirname(n), exist_ok=True)
        f.seek(at[p][0] * 2048)
        open(n, 'wb').write(f.read(at[p][1]))
    import script
    script.extract()
    e = 'work/source/eboot/EBOOT.dec.bin'
    os.makedirs(os.path.dirname(e), exist_ok=True)
    if not os.path.exists(e):
        print('Still needed:', e, '\n' + __doc__.split('.iso"')[1])
    else:
        print('program', 'ok' if sha1(e) == SHA1_EBOOT else 'DIFFERS from the one this patch was made for')


if __name__ == '__main__':
    main(sys.argv[1])
