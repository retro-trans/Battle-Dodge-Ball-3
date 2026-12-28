"""Testing aid: move the player on the story map.
  python tools/teleport.py            print the position
  python tools/teleport.py X Y        move there (sprite position; stay on a road)
The player is the entity whose type pointer is PLAYER in the entity table; the sprite copies move at
every map load, so they are found by value."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dbg

CTX, TABLE, PLAYER = 0x08945990, 0x08949000, 0x0892AD60
HEAP = 0x09D00000

d = dbg.Dbg()
i = d.read(TABLE, 0x1000).find(struct.pack('<I', PLAYER))
if i < 0:
    raise SystemExit('no player: not on a story map')
w = TABLE + i + 8
x, y = struct.unpack('<2f', d.read(w, 8))
print('at', x, y + 16, 'position word', d.read(CTX + 0xD64, 4)[::-1].hex())
if len(sys.argv) == 3:
    p = struct.pack('<2f', x, y + 16)
    q = struct.pack('<2f', float(sys.argv[1]), float(sys.argv[2]))
    b = d.read(HEAP, 0x100000)
    i = b.find(p)
    while i >= 0:
        d.write(HEAP + i, q)
        i = b.find(p, i + 1)
    d.write(w, struct.pack('<2f', float(sys.argv[1]), float(sys.argv[2]) - 16))
