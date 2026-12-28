"""Testing aid: put fighters out of the running dodgeball match by setting their HP to 0 in emulator memory.
  python tools/match.py                  show the fighters: number, hp
  python tools/match.py 0 1 2            put these numbers out (a match ends when a whole team is out)
  python tools/match.py --keep 24 30     put out everyone but these: wins the match for Freedom + Turn A
Numbers are the match's own: Riders 0-11, Ultramen 12-23, Gundams 24-35 (24 = Freedom, 30 = Turn A), not
the numbers of the name lists. 0x100 is added for outfielders and for a lone street opponent."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import dbg

STEP = 0x770
LO, HI = 0x09800000, 0x09F00000


def fighters(d):
    """[(address of HP, hp, max, record as 16 halfwords)] ordered by address"""
    m = b''.join(d.read(a, 1 << 20) for a in range(LO, HI, 1 << 20))
    h = np.frombuffer(m, '<u2')
    n = len(h) - 32
    # +0 id, +12 id again, +16 HP, +18 full HP, +20 SP, +21 full SP (always 20) (halfwords 0, 6, 8, 9, 10)
    i = np.nonzero(((h[10:10 + n] & 0xFF00) == 0x1400) & (h[0:n] == h[6:6 + n]) & (h[4:4 + n] == 0x5555) & (h[9:9 + n] >= h[8:8 + n]) & (h[9:9 + n] > 0) & (h[9:9 + n] < 1000))[0]
    if not len(i):
        return []
    # one record per STEP: our infield, our outfield, their infield, their outfield
    k = int(i[0])
    st = STEP // 2
    while k >= st and h[k - st + 10] & 0xFF00 == 0x1400:
        k -= st
    out = []
    while k < n and h[k + 10] & 0xFF00 == 0x1400:
        r = h[k:k + 24]
        out.append((LO + 2 * (k + 8), int(r[8]), int(r[9]), [int(x) for x in r]))
        k += st
    return out


def main():
    d = dbg.Dbg()
    f = fighters(d)
    if not f:
        raise SystemExit('no match running')
    a = sys.argv[1:]
    keep = {int(x, 0) for x in a[1:]} if a[:1] == ['--keep'] else None
    out = set() if keep else {int(x, 0) for x in a}
    for a, hp, mx, r in f:
        if not out and not keep:
            print('%3d%s  HP %3d/%3d  at %08x' % (r[0] & 0xFF, ' outfield' if r[0] >> 8 else '         ', hp, mx, a))
        elif r[0] in out or keep and r[0] not in keep:
            d.write(a, b'\0\0')
            d.write(a - 0x354, b'\0\0')          # working copy used on court


if __name__ == '__main__':
    main()
