"""Program patches: per-glyph text advance, and the UTF-8 strings.

EBOOT.dec.bin is the decrypted program (PRX). Addresses are load addresses: segment 0 is
loaded at 0x08804000 from file offset 0xC0. The added code finds its table relative to the
program counter, so it does not depend on the load address.

The text layout code moves the pen by one of two constants (narrow 8, wide 16, half of each
when the kind changes). The four places that do this now call one routine:
    advance = W[code] + 4 * (next is wide - this is wide)
W is a 128-byte table in the space left by a shortened message.
"""
import struct

import keystone

BASE = 0x08804000
SEG0 = 0xC0
TABLE_SLOT = 0x10E920          # file offset of the longest message (auto-save notice)
WIDE_FIRST, WIDE_COUNT = 0x10E, 0x3F6

HELPER = 0x088CD630            # inside the replaced code of the main site


def off(va):
    return va - BASE + SEG0


def asm(va, src):
    """Assemble at va. 'b 0x..' and 'bal 0x..' are encoded here: keystone takes no absolute targets."""
    lines = [l.strip() for l in src.strip().split('\n')]
    n = 0
    for i, l in enumerate(lines):
        if l.endswith(':'):
            continue
        op, _, arg = l.partition(' ')
        if op in ('b', 'bal') and arg.startswith('0x'):
            rel = (int(arg, 16) - (va + 4 * n + 4)) >> 2
            lines[i] = '.word 0x%08x' % ((0x10000000 if op == 'b' else 0x04110000) | rel & 0xFFFF)
        n += 1
    ks = keystone.Ks(keystone.KS_ARCH_MIPS, keystone.KS_MODE_MIPS32 | keystone.KS_MODE_LITTLE_ENDIAN)
    code, _ = ks.asm('.set noreorder\n.set noat\n' + '\n'.join(lines), va)
    assert len(code) == 4 * n, (len(code), n)
    return bytes(code)


# site: (first replaced address, last replaced address, source); the word at `last` + 4 stays
SITES = [
    # name filled in for the leader mark: this code in s0, next in a2
    (0x088CD380, 0x088CD40C, 'bal {h}\n move $a0,$s0\n b 0x088CD410\n add.s $f24,$f24,$f12'),
    # code before the leader mark: next = first code of the name
    (0x088CD5C8, 0x088CD60C, 'lhu $a2,0xC($fp)\n lbu $s1,9($s7)\n bal {h}\n move $a0,$s0\n b 0x088CD610\n add.s $f24,$f24,$f12'),
    # ordinary text
    (0x088CD61C, 0x088CD62C, 'lbu $s1,9($s7)\n bal {h}\n move $a0,$s0\n b 0x088CD6B0\n add.s $f24,$f24,$f12'),
    # second layout routine
    (0x088CCE84, 0x088CCF1C, 'lhu $a2,0xC($sp)\n lbu $s1,9($s3)\n bal {h}\n move $a0,$s0\n b 0x088CCF20\n add.s $f24,$f24,$f12'),
]
HELPER_LAST = 0x088CD6AC


def helper(table_va):
    here = HELPER + 4 * 13     # address left in ra by the inner bal, checked in patch_code
    d = table_va - here
    hi = (d + 0x8000) >> 16
    lo = d - (hi << 16)
    return f'''
 move $t9,$ra
 addiu $t1,$a0,-{WIDE_FIRST}
 sltiu $t1,$t1,{WIDE_COUNT}
 addiu $t2,$a2,-{WIDE_FIRST}
 sltiu $t2,$t2,{WIDE_COUNT}
 subu $t2,$t2,$t1
 bnez $t1,done
 li $t0,16
 sltiu $t3,$a0,128
 beqz $t3,done
 li $t0,8
 bal next
 nop
next:
 lui $t3,{hi}
 addiu $t3,$t3,{lo}
 addu $t3,$t3,$ra
 addu $t3,$t3,$a0
 lbu $t0,0($t3)
done:
 sll $t2,$t2,2
 addu $t0,$t0,$t2
 mtc1 $t0,$f12
 jr $t9
 cvt.s.w $f12,$f12'''


def put(d, va, last, code):
    room = last + 4 - va
    assert len(code) <= room, 'patch at %08X too long: %d > %d' % (va, len(code), room)
    d[off(va):off(va) + room] = code + bytes(room - len(code))


# (address, old instruction, new instruction): room for 180 glyphs on screen instead of 122.
# 58 more glyphs * 14 layers * 2 buffers * 108 bytes + 58 * 44 = 178 KB, so the game's main heap
# is created 192 KB larger (0x11D0000 -> 0x1200000) and keeps its old free space.
CAPACITY = 180
WORDS = [
    (0x08836088, 0x3405007A, 0x34050000 | CAPACITY),       # li a1, count
    (0x08835EC8, 0x3C04011D, 0x3C040120),                  # lui a0, heap size
    # match display: names 6 px further left (16/24/32 and 304/312/320 before), clear of the HP numbers
    (0x0883CE2C, 0x3C044180, 0x3C044120),                  # left row 1:  10.0
    (0x0883CE48, 0x3C0541C0, 0x3C054190),                  # left row 2:  18.0
    (0x0883CE64, 0x3C054200, 0x3C0541D0),                  # left row 3:  26.0
    (0x0883CF58, 0x3C054398, 0x3C054395),                  # right row 1: 298.0
    (0x0883CF68, 0x3C05439C, 0x3C054399),                  # right row 2: 306.0
    (0x0883CF78, 0xE4800040, 0x3C05439D),                  # right row 3: 314.0 in its own register; takes the
    (0x0883CF80, 0xE48C0048, 0x44850000),                  # place of two stores of 0 to memory that is 0 already
    (0x0883CF84, 0xE48C004C, 0xE4800040),
]


def patch_code(d, widths, table_off):
    for va, a, b in WORDS:
        assert struct.unpack_from('<I', d, off(va))[0] == a, hex(va)
        struct.pack_into('<I', d, off(va), b)
    for va, last, src in SITES:
        put(d, va, last, asm(va, src.format(h=hex(HELPER))))
    put(d, HELPER, HELPER_LAST, asm(HELPER, helper(table_off - SEG0 + BASE)))
    d[table_off:table_off + 128] = bytes(widths)


def slot(d, o):
    """-> (string bytes at o, bytes available without the terminator)"""
    e = d.index(b'\0', o)
    n = e
    while d[n] == 0:
        n += 1
    return bytes(d[o:e]), n - o - 1


def put_strings(d, table):
    """table: {file offset: English}; each string stays in its own slot."""
    for o, s in sorted(table.items()):
        old, cap = slot(d, o)
        b = s.encode('utf-8')
        assert len(b) <= cap, 'string %06x: %d bytes, room for %d: %r' % (o, len(b), cap, s)
        d[o:o + cap + 1] = b + bytes(cap + 1 - len(b))
