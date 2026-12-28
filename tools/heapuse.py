"""How much of the game's main heap has never been touched since start (the game fills it with 0x55).
  python tools/heapuse.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import dbg

START, SIZE = 0x08B4F000, 0x01300000
d = dbg.Dbg()
m = np.frombuffer(b''.join(d.read(a, 1 << 20) for a in range(START, START + SIZE, 1 << 20)), '<u4')
free = m == 0x55555555
e = np.diff(np.concatenate([[0], free.astype(np.int8), [0]]))
runs = sorted(((int(b - a) * 4, START + int(a) * 4) for a, b in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0])), reverse=True)[:5]
print('untouched: %d KB of %d KB' % (free.sum() * 4 // 1024, SIZE // 1024))
for n, a in runs:
    print('  %6d KB at %08x' % (n // 1024, a))
