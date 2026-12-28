"""Testing aid: start the story on another planet (0-4).
  python tools/planet.py 2
Use it while the opening narration of a new game is on screen, then page through the narration.
A raw position word also works, but only a valid one: position 0x10D reached this way crashes the
original game too."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dbg

CTX = 0x08945990
START = (0x050C, 0x10913, 0x2081E, 0x30028, 0x40731)    # start position word of each planet (table at 0891cb38)

d = dbg.Dbg()
p = int(sys.argv[1], 0)                              # planet number, or a position word such as 0x10D
if p < 5:
    p = START[p]
print('position was', d.read(CTX + 0xD64, 4)[::-1].hex())
for o in (0xD64, 0x910):
    d.write(CTX + o, p.to_bytes(4, 'little'))
