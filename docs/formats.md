# Formats and changes

## Files on the disc

| File | Use | In the patch |
| --- | --- | --- |
| `SYSDIR/EBOOT.BIN` | program | replaced by the decrypted program with patches |
| `DAT/def_arc.irarc`, `.irlst` | archive: texts, fonts, sprites (219 members) | rebuilt |
| `PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG`, `DAT/rom/*.PNG` | title, icons | replaced in place |
| `DAT/z_noise00.bin` | filler data | its start now holds the bigger archive; its directory entry begins behind it |
| `DAT/install.bin` | short install description in Japanese | untouched: the program has no reference to it |

The image keeps its size, and all other bytes are identical (`tools/verify.py`).

## Archive

`.irlst`: count, then id, offset, size, type for each member. Text members (type 0) hold scene steps (kind 0x0E, untouched) and a string block (kind 0x0D);
see `tools/textblk.py` for the codes. Sprite members hold a paletted texture and quads; see `tools/iobj.py`.

## Text windows

| Text | Lines | Width in pixels |
| --- | ---: | ---: |
| Speech | 2 | 268 |
| Narration | 3 | 344 |
| Map signs | 3 | 268 |
| Shop description | 2 | 262 |
| Name in the match display | 1 | 85 |

A page that needs more lines becomes two pages with the same portrait and window.

## Program patches (`tools/eboot.py`)

- Text layout: the fixed 8 or 16 pixel step is replaced by a 128-byte width table.
- Glyphs per text: 122 -> 180.
- Main memory pool: +192 KB.
- Names in the match display: 6 pixels further left.
- Strings: rewritten inside their own space.

## Real hardware

Tested only in PPSSPP, not on a PSP. Points that could matter there:

- The program is a decrypted EBOOT, so the console needs custom firmware.
- The bigger pool (+192 KB) assumes that much user memory is free. After a tournament and a chapter, about 5.8 MB of the 19 MB pool had never been touched.
- Ten textures are twice as high and take 16-128 KB more each while loaded. Their sizes stay within the 512-pixel limit of the hardware.
- Loading times from a real UMD or Memory Stick were not measured. The archive sits right at the start of a file further out on the disc.
