# Playtest, v0.8.0

v0.8.0 is the same image as the local build 0.2.2, which only redraws the ":" after HP and SP on the VS screen and the trade cards. Seen on that image: cold boot, league load, VS, one match
(won with the match aid) and the trade screens. Everything below was seen on v0.2.1 or the builds before it.

PPSSPP, headless, volume off. Three story matches on planet 1 were won with the buttons only. For the rest, testing aids were used:
`match.py` (puts opponents out), `teleport.py` (moves the player on the map) and `planet.py` (starts a new game on a later planet).
The full record, with 133 screenshots, is kept outside this repository.

## Seen in the running game

- Boot without and with system data, logos, title, options with all three key configs, saving and loading, also a save made with the original game.
- Planet 1: signs, shop, street matches, recruiting, defeat and Continue, pause and controls, tournament from the opening to the final.
- Planets 2 to 5 in one run from the planet 1 save: first scenes, maps, recruits, temples, bosses, chapter narration and saves.
- Last boss, ending narration, staff roll, "THE END", cleared save.
- Super Battle League: intro, team select, details, VS, match, defeat and win messages, share EXP, load details. Training.

Seen on the packaged v0.2.1 image itself: cold boot, title, save and load, planet 4 start and first match, planet 5 start, last boss, ending,
staff roll up to the sales staff, league team select, VS, match and pause. The rest was seen on builds 0.2.0 and 0.2.1 before it;
the last change touched only three form names and the staff roll.

## Not seen in the running game

- Super Battle League title ending and fifth-title ending with the new font (seen in v0.1.0 with the old one).
- The question "Finish without sharing EXP?" (B03): no way was found to bring it up; checked in the rendered picture only.
- Two of the three named shadows on planet 5, most dark challengers on the roads of planets 2 to 5, the shops of planets 2 to 5.
- Story scenes with a leader other than Freedom Gundam.
- A complete playthrough without testing aids.
- A real PSP. The patch uses 192 KB more memory and larger textures.

These texts passed the same checks as the rest: codes, glyphs, line widths and line counts.
