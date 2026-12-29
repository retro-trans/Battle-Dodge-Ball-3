# Battle Dodge Ball 3 — translation project

An English translation of **Battle Dodge Ball 3** (PlayStation Portable, Bandai Namco Games, 2012), and the tools it is built with.
It supports the Japanese disc, **ULJS-00468**.

## Contribute

All text is translated and every chapter has been seen in English, but no human has proofread the script and nobody has tried it on a real
PSP yet. To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

The parts that most need a player are listed under [Status](#status).

## Play it

The latest release is **[v0.8.0](https://github.com/retro-trans/Battle-Dodge-Ball-3/releases/tag/v0.8.0)**, the first public one.

Version 0.8.0 covers:

- The story mode, True Dodgeball King Legend, from the opening to the staff roll.
- Super Battle League and Training.
- Menus, shop, map signs, special shot lines, save screens and system messages.
- Text in pictures: title logo, menus, planet signs, tournament bracket, staff roll, and the icons on the PSP menu.
- A proportional English font.

### Apply

Open [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest), refresh the catalog, choose **Automatic**, select your
Japanese ISO and choose **Latest**. It checks the image, downloads the patch and writes a new ISO.

To patch by hand, use Delta Patcher or xdelta3 with the file below.

| Platform | Edition | Required input | Patch |
| --- | --- | --- | --- |
| PSP | Japanese disc (ULJS-00468) | Original `.iso` | [Battle-Dodge-Ball-3-English-v0.8.0.xdelta](https://github.com/retro-trans/Battle-Dodge-Ball-3/releases/download/v0.8.0/Battle-Dodge-Ball-3-English-v0.8.0.xdelta) |

    xdelta3 -d -s "Battle Dodgeball 3 (Japan) [PSP].iso" Battle-Dodge-Ball-3-English-v0.8.0.xdelta "Battle Dodge Ball 3 (EN v0.8.0).iso"

Both images are 901,447,680 bytes. A CSO or CHD has to be converted to ISO first.

| ISO | SHA-1 | SHA-256 |
| --- | --- | --- |
| Japanese | `4bccac1d1cb4a2d67d41380183f45a97452ba2b1` | `39a8c5151513bb8d9a81d804847eac097fecbe5df0cb8fa999cc76758b273068` |
| English v0.8.0 | `1748bedb8ffef6e9abc57ed7ed997a1e3686daad` | `8a41fc89160ddf57a2eb61c907a7647f41930795b91f844308914505ccb6b2f7` |

**Start the patched game from a cold boot.** Emulator save states from the Japanese disc keep the old program in memory. Normal saves work
both ways between the Japanese and the English game.

The patch has only been tested in PPSSPP. A real PSP needs custom firmware to run it, and
[docs/formats.md](docs/formats.md#real-hardware) lists what could matter there.

## Translate it

To fix a line, or to take the game into another language, edit the files in [work/translation/en/](work/translation/en): `story`, `battle`,
`lists` (names, shop, signs), `eboot` (system messages) and `labels` (text in pictures). In the script files each entry is a list of
pages. Lines are wrapped for you, and `|` forces a line break.

Put `Battle Dodgeball 3 (Japan) [PSP].iso` in this folder, then:

```sh
python tools/setup.py "Battle Dodgeball 3 (Japan) [PSP].iso"     # unpack; it explains how to get the decrypted program from PPSSPP
#   ... edit the text ...
python tools/script.py check                                     # codes, letters, line widths, line counts
mkdir -p work/output
python tools/build.py "Battle Dodgeball 3 (Japan) [PSP].iso" "work/output/Battle Dodge Ball 3 (EN v0.8.0).iso"
python tools/verify.py "Battle Dodgeball 3 (Japan) [PSP].iso" "work/output/Battle Dodge Ball 3 (EN v0.8.0).iso"
```

Without any changes this rebuilds the exact 0.8.0 image above.

## What is here

| Path | Contents |
| --- | --- |
| [docs/tools.md](docs/tools.md) | **start here**: every tool, the build steps, debug tools and addresses |
| [docs/formats.md](docs/formats.md) | how the disc, archive and text windows work, and what the patch changes |
| [docs/coverage.md](docs/coverage.md) | what is translated and what is kept, with counts |
| [docs/playtest.md](docs/playtest.md) | what has and has not been seen in the running game |
| [tools/](tools) | extraction, build, checking, patch and playtest tools |
| [work/translation/en/](work/translation/en) | the English translation |
| [work/glossary/](work/glossary) | character names and terms |
| [work/ui/](work/ui) | screenshots, label positions and ids of the interface |
| [BASE_RULES.md](BASE_RULES.md) | general rules for a project like this |
| [CHANGELOG.md](CHANGELOG.md) | every version and what changed |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

You need Python 3:

```sh
pip install numpy pillow keystone-engine
```

The tools read the disc image and never change it. The patched copy goes to `work/output`. `package.py` also needs
[xdelta3](https://github.com/jmacd/xdelta). The playtest tools (`emu.py`, `walk.py`, `match.py`, `planet.py`, `teleport.py`) need a headless
PPSSPP in `work/emulator/headless`. You do not need them to build.

## Do not sell this

This patch is free. Do not sell it, and do not sell anything made with it: no pre-patched discs or images, no loaded memory cards or
consoles, no paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The tools are under
[PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The English text, docs and patches are under [CC BY-NC 4.0](LICENSE-TEXT.txt).
[LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation of a game published by Bandai Namco. This repository has no disc image and no Japanese script. You need
your own copy of the game.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools and reverse engineering were done with Claude (Anthropic), directed by pow. The translation is machine-produced
and then edited by machine passes.

Font: [Fusion Pixel Font](https://github.com/TakWolf/fusion-pixel-font) by TakWolf, under the
[SIL Open Font License 1.1](tools/fonts/fusion-pixel/OFL.txt).

## Status

| | |
| --- | --- |
| Translation | complete: 368 script records, 129 program strings, 487 picture labels ([details](docs/coverage.md)) |
| Human proofreading | not started. The script has had three machine passes: accuracy, editing, proofreading |
| Playtesting | partial, in PPSSPP only ([details](docs/playtest.md)) |

**Seen in English:** all five planets from the first scene to the boss, the tournament, the ending and staff roll, Super Battle League and
Training. Three matches were won by normal play. Most of the others were ended with testing aids.

**Not seen yet:** a full playthrough without testing aids, the league title endings with the current font, story scenes with a leader other
than Freedom Gundam, some optional opponents, and anything on a real console.
