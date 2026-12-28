"""IOBJ sprite members of def_arc: paletted texture + list of quads.

Member: u32 1, u32 8, u32 0, u32 0x14, u32 size, then the IOBJ block:
  +0  'IOBJ', u32 0x18, u32 PTGT offset, u32 texture offset, u32 1, u32 texture offset
  +PTGT 'PTGT', u32 1, u32 n, n * (u32 offset, u16 nquads, u8, u8)
        each object: nquads * 4 vertices of 5 floats (u, v, x, y, z); each
        offset counts from its own table entry (PTGT + 12 + 8 * index)
  +tex  0x80 header: u32 size, u32 w, u32 h, u32 fmt(5 = 8 bit), ... ; palette 256*RGBA; pixels
"""
import struct

import numpy as np
from PIL import Image


class Iobj:
    def __init__(self, data):
        self.d = bytearray(data)
        assert data[0x14:0x18] == b'IOBJ'
        self.tg, self.tx = struct.unpack_from('<2I', data, 0x14 + 8)
        self.tx += 0x14
        self.tg += 0x14
        self.size, self.w, self.h, self.fmt = struct.unpack_from('<4I', data, self.tx)

    # texture ---------------------------------------------------------------
    @property
    def swizzled(self):
        """Header word 9: 1 = PSP 16x8 byte block order, 0 = linear."""
        return struct.unpack_from('<I', self.d, self.tx + 36)[0] == 1

    def palette(self):
        return np.frombuffer(bytes(self.d[self.tx + 0x80:self.tx + 0x480]), np.uint8).reshape(256, 4).copy()

    def set_palette(self, pal):
        self.d[self.tx + 0x80:self.tx + 0x480] = np.asarray(pal, np.uint8).tobytes()

    def pixels(self):
        """Palette indices, shape (h, w), linear order."""
        o = self.tx + 0x480
        a = np.frombuffer(bytes(self.d[o:o + self.w * self.h]), np.uint8)
        if self.swizzled:
            a = a.reshape(self.h // 8, self.w // 16, 8, 16).transpose(0, 2, 1, 3)
        return a.reshape(self.h, self.w).copy()

    def set_pixels(self, a):
        a = np.asarray(a, np.uint8)
        assert a.shape == (self.h, self.w)
        if self.swizzled:
            a = a.reshape(self.h // 8, 8, self.w // 16, 16).transpose(0, 2, 1, 3)
        o = self.tx + 0x480
        self.d[o:o + self.w * self.h] = a.tobytes()

    def image(self):
        return Image.fromarray(self.palette()[self.pixels()], 'RGBA')

    # quads -----------------------------------------------------------------
    def objects(self):
        if self.d[self.tg:self.tg + 4] != b'PTGT':
            return []
        n, = struct.unpack_from('<I', self.d, self.tg + 8)
        return [struct.unpack_from('<IH2B', self.d, self.tg + 12 + 8 * i) for i in range(n)]

    def quads(self, i):
        """Object i as an array (nquads, 4, 5): u, v, x, y, z per vertex."""
        off, n = self.objects()[i][:2]
        a = self.tg + 12 + 8 * i + off
        return np.frombuffer(bytes(self.d[a:a + n * 80]), '<f4').reshape(n, 4, 5).copy()

    def set_quads(self, i, q):
        """Overwrite object i in place; the number of quads cannot change."""
        off, n = self.objects()[i][:2]
        a = self.tg + 12 + 8 * i + off
        q = np.asarray(q, '<f4')
        assert q.shape == (n, 4, 5)
        self.d[a:a + n * 80] = q.tobytes()

    def grow(self):
        """Double the texture height; the new half is empty. u, v values are fractions, so all v halve."""
        px, w, h = self.pixels(), self.w, self.h
        assert h < 512, 'textures over 512 lines are not possible on the PSP'
        pal = self.palette()
        clear = int(np.nonzero(pal[:, 3] == 0)[0][0])
        qs = [self.quads(i) for i in range(len(self.objects()))]
        self.h = h * 2
        n = w * self.h
        for word, v in ((0, n + 0x400), (2, self.h), (14, n), (17, self.h), (20, n * 8), (26, n + 0x436)):
            struct.pack_into('<I', self.d, self.tx + 4 * word, v)
        self.size = n + 0x400
        del self.d[self.tx + 0x480:]
        self.d += bytes(n)
        struct.pack_into('<I', self.d, 0x10, len(self.d) - 0x14)
        self.set_pixels(np.concatenate([px, np.full((h, w), clear, np.uint8)]))
        for i, q in enumerate(qs):
            if len(q):
                q[:, :, 1] /= 2
                self.set_quads(i, q)

    def set_all_quads(self, qs):
        """New quads for every object; counts may change, the texture moves if needed."""
        old = self.objects()
        assert len(qs) == len(old)
        n = len(old)
        tab = bytearray(self.d[self.tg:self.tg + 12])
        body = bytearray()
        for i, (q, o) in enumerate(zip(qs, old)):
            tab += struct.pack('<IH2B', 8 * n + len(body) - 8 * i, len(q), o[2], o[3])
            body += np.asarray(q, '<f4').tobytes()
        tex = self.d[self.tx:]
        head = self.d[:self.tg] + tab + body
        room = self.tx if self.tx >= len(head) else -(-(len(head) - 0x14) // 0x80) * 0x80 + 0x14
        head += bytes(room - len(head))
        self.tx = room
        for at, v in ((0x10, len(head) + len(tex) - 0x14), (0x14 + 12, room - 0x14), (0x14 + 20, room - 0x14)):
            struct.pack_into('<I', head, at, v)
        self.d = head + tex

    def bytes(self):
        return bytes(self.d)
