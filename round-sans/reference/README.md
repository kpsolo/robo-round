# Reference fonts

The checks compare the built font with these two files. Do not edit or replace them without a reason
written in [doc/7-decisions.md](../../doc/7-decisions.md).

| File | What it is | Used by |
|---|---|---|
| `RobotoFlex.ttf` | The original Roboto Flex variable font, version 3.200, unchanged. SIL Open Font License, see `../OFL.txt` | `tools/check_round.py`: with `ROND` 0 our font must match it |
| `RoundSans-before-latin-kerning.ttf` | Our own build of 27 December 2026, from before `tools/latin_kerning.py` ran | `tools/check_latin.py`: Regular must be spaced as in this build |
