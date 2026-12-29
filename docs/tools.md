# Tools

Run everything from the project root. Needs Python 3 with numpy, Pillow, keystone-engine; `xdelta3` for the patch.

## Build

| Step | Command |
| --- | --- |
| 1. Unpack your own disc image | `python tools/setup.py "Battle Dodgeball 3 (Japan) [PSP].iso"` (it says how to get the decrypted program) |
| 2. Check the texts | `python tools/script.py check` |
| 3. Build | `python tools/build.py "Battle Dodgeball 3 (Japan) [PSP].iso" "work/output/Battle Dodge Ball 3 (EN v0.8.0).iso"` |
| 4. Verify | `python tools/verify.py SOURCE.iso BUILT.iso docs/verify_report.json` |
| 5. Patch, tested on a clean image | `python tools/package.py 0.8.0` (`XDELTA3_EXE` = path of xdelta3) |
| Before a commit | `python tools/strip_jp.py` |
| Coverage table | `python tools/coverage.py` |

`build.py --reuse` patches an earlier output again and keeps pictures in `work/cache`; use it only for test builds.
Texts are in `work/translation/en/*.txt` and `labels.json` (format at the top of `tools/script.py`). A fresh clone builds from the `*.en.json` copies.

### Font

All drawn text uses [Fusion Pixel Font](https://github.com/TakWolf/fusion-pixel-font) (SIL Open Font License 1.1), release 2026.11.10. The Latin parts and
the licences are in `tools/fonts/fusion-pixel`; `python tools/fetch_font.py` downloads the pinned release again, checks it and rewrites them.
`tools/font.py` puts the 12 px letters into the game's 8 x 16 cells (1 pixel edge, own narrow W and ellipsis) and holds the widths.
A new font changes every width: run `script.py check`, then look at `uiview.py draw OUT.png MEMBER --en` for the pictures.

## Looking things up

| Tool | Use |
| --- | --- |
| `irarc.py` | list or unpack the archive |
| `isols.py` | list or unpack a disc image |
| `uiview.py` | draw a sprite member, original or `--en`, or list its quads |
| `labels.py` | numbered sheet of the text labels in sprite members |
| `uiarchive.py` | rewrite `work/ui` (English sheets, label ids, coordinates) |
| `pngs.py` | write out the menu icons and backgrounds |

## Debug tools (PPSSPP)

`emu.py` runs a headless PPSSPP from `work/emulator/headless`: no window, no sound. `PPSSPP_PORT` picks the instance (default 45800);
45801 can run the original game next to it. Only processes it started are stopped.

| Tool | Use |
| --- | --- |
| `emu.py start ISO [--ms DIR] [--speed 400]`, `emu.py stop` | start, stop |
| `walk.py out.png "circle 3" "~down 1" "- 2 name"` | press buttons, collect screenshots; a third word also saves a named picture |
| `ppsspp_ctl.py`, `dbg.py` | debugger link: buttons, screenshots, memory |
| `match.py [--keep 24 30]` | list fighters, or end the match |
| `planet.py N` | during the opening of a new game: start on planet 0-4 |
| `teleport.py X Y` | move on the story map |
| `heapuse.py` | main pool never touched since start |

They change emulator memory only. Not built: hot reload and free scene preview (steps 6 and 7 of the guide). A build takes about ten seconds and a
fresh boot reaches any planet in about 25, so ordinary boots were used.

### Addresses (decrypted program, loaded at 0x08804000)

File offset = address - 0x08804000 + 0xC0.

| Address | Meaning |
| --- | --- |
| 08945990 | game context; byte 0 scene kind, byte 1 sub-scene |
| +0xC64 | scene index into the code table at 0891C6C0 (type 1 = chapter narration, code 0x0C = staff roll) |
| +0xD64 | story position word (start of each planet: table at 0891CB38); 0x40736 = last boss |
| 08946350 | league win mask, 15 bits |
| 089458D4 | league cycle, 0-based |
| 08949000 | entity table; the player's type pointer is 0892AD60 |

A position word that the story never reaches (0x10D from the opening) crashes the original game too.
