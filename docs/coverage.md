# Translation coverage, v0.2.2

Everything the player can see is in English. Counts from `python tools/coverage.py`; `tools/verify.py` reads them back out of the built image.

| Text | Records | In English | No text | Kept |
| --- | ---: | ---: | ---: | ---: |
| Developer tests (kept) | 108 | 0 | 0 | 108 |
| Short names | 98 | 97 | 1 | 0 |
| Shop texts | 13 | 13 | 0 | 0 |
| Story opening | 2 | 2 | 0 | 0 |
| Story scenes | 101 | 101 | 0 | 0 |
| Special shot lines | 64 | 64 | 0 | 0 |
| Full names | 64 | 64 | 0 | 0 |
| Super Battle League opening | 1 | 1 | 0 | 0 |
| Super Battle League endings | 5 | 5 | 0 | 0 |
| Super Battle League match talk | 18 | 18 | 0 | 0 |
| Map signs and help | 3 | 3 | 0 | 0 |
| Program strings (saving, system messages, team and planet names) | 129 | 129 | 0 | 0 |
| Picture labels in 19 sprite members | 512 | 487 | 0 | 25 |
| PNG files (icons, backgrounds) | 7 | 7 | 0 | 0 |
| **Script total** | **477** | **368** | **1** | **108** |

Special shot lines are the lines spoken when a character uses the special shot. The record without text is an empty name.

## Kept in the original

| What | Why |
| --- | --- |
| 108 developer test records (members 54, 57-5B) | no scene uses them |
| Members 0x000, 0x002 and the notes in 0x2A0 | developer pictures, never drawn |
| `install.bin` | the program has no reference to it |
| 25 picture labels | "PAUSE", frames, names already in Latin letters; two small tags among them are repainted as ATTACK and DEFENSE by `textures.py` |
| Katakana in the Inti Creates logo | company logo |
| The single character on the ball emblem | emblem art |

## Review

1. Accuracy: every record against the Japanese, with scene and speaker.
2. Editorial: clarity and voice of each character (`work/glossary/characters.json`).
3. Final proofreading of all English text files.

Choices worth knowing: the mode name is translated ("True Dodgeball King Legend"), while English articles use a romanised form. Planet names are
invented words and have no official English spelling. Characters whose gender the game does not state are written without pronouns.
