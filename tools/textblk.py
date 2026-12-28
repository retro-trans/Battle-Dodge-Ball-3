"""Text members of def_arc (type 0): decode to editable records and encode back.

Member: u32 n, n * (u32 kind, u32 0, u32 offset, u32 size), then the blocks.
  kind 0x0E  scene steps (kept as they are)
  kind 0x0D  text: u32 0, u32 0x18, u32 0, u16 length, u16 count, 8 zero bytes,
             count * u16 string offset, string data (length bytes), padding
Codes: 00-DF one glyph; E0-EF xx one glyph, index (lead-E0)*256 + xx + E0 (kanji take two
8-pixel cells); F0..FF control codes (PARAMS bytes follow), written {F2 05} {FD}; FC is a line
break. F2 = portrait, F3 = window kind, FB = choice, FD = page end, FE = string end, FF = stop.
"""
import struct

PARAMS = {0xF0: 1, 0xF1: 1, 0xF2: 1, 0xF3: 1, 0xF4: 2, 0xF5: 1, 0xF6: 1, 0xF7: 1, 0xF8: 1, 0xFB: 2}  # bytes after a control code


def charmap(font):
    """Glyph index -> character, from the list stored in member 0x600."""
    t = font[0x100100:0x100100 + 0xA90]
    i = t.index(b'\xff\xfe')
    s = t[i + 2:]
    return [chr(c) for c in struct.unpack('<%dH' % (len(s) // 2), s) if c not in (13, 10)]


def sections(b):
    n, = struct.unpack_from('<I', b)
    return [struct.unpack_from('<4I', b, 4 + 16 * k) for k in range(n)]


def strings(x):
    """Split a kind-0x0D block into its raw strings; returns (strings, tail)."""
    n, cnt = struct.unpack_from('<2H', x, 12)
    of = struct.unpack_from('<%dH' % cnt, x, 0x18)
    base = 0x18 + 2 * cnt
    return [x[base + a:base + b] for a, b in zip(of, of[1:] + (n,))], x[base + n:]


def build_block(strs, old):
    """Rebuild a kind-0x0D block; `old` supplies the header words and the padding rule."""
    data = b''.join(strs)
    of = []
    p = 0
    for s in strs:
        of.append(p)
        p += len(s)
    assert len(data) < 0x10000, 'text block over 64 KB'
    b = old[:12] + struct.pack('<2H', len(data), len(strs)) + old[16:24]
    b += struct.pack('<%dH' % len(of), *of) + data
    return b + bytes(-len(b) % 4)


def replace_text(member, new):
    """new: raw strings for the member's only kind-0x0D block. Offsets of later blocks move."""
    secs = sections(member)
    out = bytearray()
    head = 4 + 16 * len(secs)
    table = []
    for kind, z, off, size in secs:
        x = member[off:off + size]
        if kind == 0x0D:
            x = build_block(new, x)
        table.append((kind, z, head + len(out), len(x)))
        out += x
    return struct.pack('<I', len(secs)) + b''.join(struct.pack('<4I', *t) for t in table) + bytes(out)


def decode(b, G):
    o = ''
    k = 0
    while k < len(b):
        c = b[k]
        if c < 0xE0:
            o += G[c]
            k += 1
        elif c < 0xF0:
            o += G[(c - 0xE0) * 256 + b[k + 1] + 0xE0]
            k += 2
        elif c == 0xFC:
            o += '\n'
            k += 1
        else:
            n = 1 + PARAMS.get(c, 0)
            o += '{%s}' % b[k:k + n].hex(' ').upper()
            k += n
    return o


def text_block(member):
    for kind, z, off, size in sections(member):
        if kind == 0x0D:
            return member[off:off + size]
    return None
