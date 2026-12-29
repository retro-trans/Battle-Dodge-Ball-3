# Changelog

## 0.8.0 (2026-12-29)

First public release. The same game image as 0.2.2, byte for byte, under a new version number. 0.2.2 was public for a short time and is withdrawn.

## 0.2.2 (2026-12-28)

- VS screen and trade cards: the ":" after HP and SP is redrawn in the new font, to match the letters and numbers (B11).

## 0.2.1 (2026-12-28)

Rest of the playtest: Super Battle League, Training, the tournament, planets 2 to 5, ending and staff roll.

- Team select showed "H" and "S" in place of "HP:" and "SP:" on the cards; a fault of 0.2.0 (B07).
- VS screen: "HP:" and "SP:" redrawn in the new font (B08).
- "Ultraman Dyna (Miracle)" touched the frame of its card. The form names are now written without brackets: Cosmos Luna, Dyna Miracle, Gaia V2 (B09).
- Staff roll: names on one line stand at the same height, and the debug staff in even rows (B10).

## 0.2.0 (2026-12-28)

New font, then a playtest from boot through the first matches of the story.

- All text now uses Fusion Pixel Font 12px (TakWolf, SIL Open Font License 1.1): dialogue, menus, labels, staff roll, notices.
- Numbers in panels and HP numbers in matches redrawn in the same font (B02), also "HP:" and "SP:" in panels and on the blue trade card (B06).
- Help rows: word gaps next to brackets are no longer too narrow (B01).
- "Finish without sharing EXP?" is centred (B03).
- No more single short word alone on the last line of a speech window: such lines are balanced (B04).
- Pause menu: remains of the old lettering next to "OK" and "Resume" removed (B05).

Tools: `fetch_font.py`.

## 0.1.0 (2026-12-28)

First complete English build of Battle Dodge Ball 3 (PSP, ULJS00468).

- All story, league, shop, sign, match and special shot text in English (368 records).
- All picture labels, planet signs, tournament bracket, title logo, menus, key config and staff roll in English.
- Program strings in English: save and load screens, autosave notice, system messages.
- Game title, icons and backgrounds on the PSP menu and in the save list in English.
- Proportional Latin font built from the game's own letters, with its own punctuation.
- Glyph limit per text raised from 122 to 180; main memory pool raised by 192 KB; ten textures twice as high.
- Fighter names in the match display start 6 pixels further left, so long names clear the HP numbers.
- Saves work both ways between the original and the patched game.

Tools: setup, build, verify, package, coverage, git-safe export, UI archive, and debug tools for PPSSPP.
