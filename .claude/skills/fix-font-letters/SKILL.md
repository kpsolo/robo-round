---
name: fix-font-letters
description: Fix how letters look or are spaced in the variable fonts of this repository (UFO + designspace sources with many masters, built with fontc). Use it whenever the user points at a letter, dot, accent, corner or gap that looks wrong (often with a marked-up screenshot), asks to redraw or adjust a glyph, fix kerning or spacing, add a ligature or OpenType feature, change an axis, or rebuild and test the font. Use it even when they only say something like "this looks off" or "fix these problems" about a picture of text.
---

# Fix letters in a variable font

A variable font here is not one drawing per letter. It is about 85 drawings per letter (the masters), and
every style the user sees is a mix of several of them. A fix is only a fix if it holds in all of them and
in the mixes between them. That is why this skill is mostly about method: find the real cause, change
all masters the same way with a script, rebuild, test, and look at the result.

Read `AGENTS.md` first: it has the rules and the commands. `doc/9-repo-and-scripts.md` says what each
script does, `doc/5-our-font-todo.md` what is fixed and what the known limits are, and
`doc/8-fix-log.md` which mistakes were already made here.

## 1. Understand the complaint before touching anything

The user usually shows a small screenshot with marks on it. The marks say where, not what.

1. Enlarge their picture and render the same text yourself at the same axis settings, large, next to
   letters that look right. Use `scripts/compare.py` (see below).
2. Measure instead of guessing: stroke thickness, gap, width against height, distance to the next
   letter. A number such as "the upper arm is 18% thinner than the stem" explains a complaint; "it looks a
   bit small" does not.
3. If the marks can mean two things, ask one question with two to four concrete choices and send your
   enlarged picture with it. Two wrong guesses in this project ("drop a dot" when the user wanted the
   dots merged; "stems" when they meant the dots) each cost a full rebuild.
4. For Cyrillic, and Ukrainian above all, compare with a font that native designers trust (Fixel was the
   reference here) before deciding what "right" is. `doc/1-ukrainian.md` and `doc/3-drawing-cyrillic.md`
   hold what was learned.

## 2. Find the layer where the problem starts

Fix it where it is made, or the next rebuild brings it back.

| What looks wrong | Where it lives |
|---|---|
| Shape of a letter in every style | The glyph file (`.glif`) of that letter in every master |
| Shape only in the round version | `tools/round_axis.py`, which generates the round drawings at build time |
| Space around one letter | Its advance width, in every master |
| Space between two letters | `kerning.plist` and `groups.plist` in the 69 masters that have them |
| Letters that should join, swap or stack | The feature file (`.fea`): `liga`, `ssNN`, `locl`, `ccmp`, `mark` |
| Name, version, credits | `fontinfo.plist` in every master, through `tools/rename.py` |

Trace a value back before changing it. A wrong kerning value may be missing in the master (the compiler
reads a missing pair as 0), or it may be right in the master and wrong only between masters.

## 3. Change all masters with a script

Never edit 85 files by hand, and never edit one master alone: masters must keep the same number of points,
in the same order, with the same types, or the font cannot interpolate.

Put the change in `tools/` as a script (or extend the one that owns that data). The existing tools show the
pattern, and it has saved this project several times:

- **Safe to run again.** Running it twice must change nothing the second time. Give it `--check`, which
  only reports. After a real run, `--check` must report 0 changes.
- **Work everything out before writing anything.** If a master surprises the script (another point order,
  a slanted outline), stop with a clear error. A half-finished run leaves masters that no longer match.
  If that happens, do not build; fix the script, restore the touched files with git, and run again.
- **Change as little as possible.** Keep every good original value. The default master (Regular) stays
  as it is unless the user asked to change it. Sharp (`ROND` 0) outlines must keep matching the original
  font unless the change is meant for them.
- **Mind the special masters.** Slanted masters need x measured without the slant (x − tan 10° × y).
  The 16 parametric masters have no kerning, so nothing can make room for a shape that grows there.
- **Mind the in-between masters.** A master in the middle of an axis also shapes styles far from it
  (display Bold shapes condensed display Bold). A change that is fine in every master can still collide
  between them; only the checks on the built font show that.
- Derived data has an order: `latin_kerning.py`, then `ukrainian.py`, then `cyrillic_kerning.py`, then `ukrainian_pairs.py`, then
  `round_axis.py`, then fontc. Rerun what comes after the thing you changed.

Git is the backup. Before a risky run make sure the sources are committed or at least known to be clean,
so one path can be restored without losing other work.

## 4. Build

- `tools/build.py` builds and runs every check in 2 to 4 minutes. Run it in the background and keep
  working (docs, the check you will need). It refuses a second build, because two would share
  `build/round`. If you change a tool while a build runs, stop that build and start again, or it ships
  the old code.
- For a shape change, try it first on a small font: `tools/build.py --preview "їїЖк"`. That takes about
  20 seconds and shows whether the idea works.
- A feature change does not need new outlines: `tools/build.py --quick`. A kerning or groups change needs the
  full build, because heavy round letters are as wide as the kerning allows.
- `build.py` keeps the build before the last one as `build/previous.ttf`. Copy it aside if you will build
  more than once; the pictures need the state from before your change.
- When you read a build log, make sure it is from this build. Check the time of the font file.

## 5. Test, then look

`tools/build.py` runs all four checks after a build; `tools/build.py --check` runs them alone, in under a
minute. Results are in `build/check-*.txt`.

When a check fails, first find out which is wrong, the font or the check. Measure the failing pair in the
old and the new build. Then either fix the font, or correct the check and say why in a comment. Do not
loosen a limit just to get a pass; a real limit that stays goes into the check as a named known case and
into `doc/5-our-font-todo.md`.

Passing checks are not enough: they only know what someone thought to measure. Render before and after:

```
.venv/Scripts/python.exe -X utf8 .claude/skills/fix-font-letters/scripts/compare.py --font OLD.ttf --font NEW.ttf --text "їїЖк" --base "ROND=100,opsz=14" --style "wght=800,wdth=115" --out shot.png
```

Look at the picture yourself. Check the style from the user's screenshot, then the extremes (leave out
`--style` to get them): heaviest, lightest, narrowest, widest, largest optical size, slanted, and both
ends of `ROND`. Most surprises in this project showed up in Black and in condensed display styles.
`--features "ss01"` turns a feature on.

## 6. Report

Send the before-and-after picture, then say plainly:

- what changed and in which letters, with the measured numbers;
- which checks ran and that they pass (or what does not);
- what is not verified: styles nobody looked at, estimates, and that no native reader has reviewed
  Ukrainian letters unless one has;
- anything else you changed on the way (a check, a doc).

Update the docs as the table in `AGENTS.md` says: the "Fixed" table in `doc/5-our-font-todo.md`, a row in
`doc/8-fix-log.md`, a decision in `doc/7-decisions.md` if you chose between alternatives. Commit and push only when the user asks.
