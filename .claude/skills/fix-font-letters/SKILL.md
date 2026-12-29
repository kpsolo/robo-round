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
   bit small" does not. For a complaint about the round design, measure the same thing at `ROND` 0 first:
   if the sharp letter has it too, rounding is not the cause; if only the round one has it, the number
   says how much rounding took (round `x` was 25% narrower than sharp `x` in wide Black).
3. If the marks can mean two things, ask one question with two to four concrete choices and send your
   enlarged picture with it. Two wrong guesses in this project ("drop a dot" when the user wanted the
   dots merged; "stems" when they meant the dots) each cost a full rebuild.
4. When the open question is "how much", do not pick a number for the user. Build two or three options and
   let them choose from one picture (section 4). Their choice, and the date, go into the docs.
5. For Cyrillic, and Ukrainian above all, compare with a font that native designers trust (Fixel was the
   reference here) before deciding what "right" is. `doc/1-ukrainian.md` and `doc/3-drawing-cyrillic.md`
   hold what was learned.

## 2. Find the layer where the problem starts

Fix it where it is made, or the next rebuild brings it back.

| What looks wrong | Where it lives |
|---|---|
| Shape of a letter in every style | The glyph file (`.glif`) of that letter in every master |
| Shape only in the round version | `tools/round_axis.py`, which generates the round drawings at build time |
| Shape only between sharp and round (a notch, knob or bump at roundness 20 to 80) | Also `round_axis.py`. The font moves every point in a straight line from its sharp to its round place, so the two drawings must pair their points sensibly (decision D30) |
| A Cyrillic letter that looks like a Latin one (х, а, о, с) | Often built from the Latin glyph as a part; fix that one and check both |
| Space around one letter | Its advance width, in every master |
| Space between two letters | `kerning.plist` and `groups.plist` in the 69 masters that have them |
| A round letter that stands far from its neighbours in one style | The side-room rule in `round_axis.py`: one tightly kerned pair can hold a whole side. `ROUND_SHOW="x"` lists the pairs. Kerning is shared by sharp and round, so it cannot fix this |
| A round letter that looks crooked or lopsided | Corrections in the sharp drawing that only work with flat ends (unequal strokes, shifted halves). Read its point coordinates |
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
- **Mind what a letter is made of.** Read the outline before planning: `x` is two crossing strokes, not one
  outline; the counter of `д` is not a contour; `х` is the Latin `x`. Letters drawn apart from their
  look-alike (`ҳ`, `ӿ`) do not follow it. Say so in the report and in `doc/5-our-font-todo.md`.
- **Size a correction by what was lost.** A rule tuned in one style ("15% wider") runs in all 85 masters. In
  wide Black it gave back part of what rounding took from `x`; in condensed display Bold, where rounding
  takes little, it made the round letter wider than the sharp one and pushed it into the dots of `ї`.
  Measure the loss in each master and give back a share of it. Before the full build, measure the options
  in condensed and display styles as well, not only in the style of the screenshot.
- **Mind the later steps.** `round_axis.py` reshapes some letters after rounding (the bowl of я, the arm of
  r and k, the strokes of x, the quotes). After any change to how outlines are built, look at those letters
  too, not only at the ones in the request.
- **Mind the in-between masters.** A master in the middle of an axis also shapes styles far from it
  (display Bold shapes condensed display Bold). A change that is fine in every master can still collide
  between them; only the checks on the built font show that.
- Derived data has an order: `latin_kerning.py`, then `ukrainian.py`, then `cyrillic_kerning.py`, then `ukrainian_pairs.py`, then
  `round_axis.py`, then fontc. Rerun what comes after the thing you changed.

Git is the backup. Before a risky run make sure the sources are committed or at least known to be clean,
so one path can be restored without losing other work.

## 4. Try it small, offer choices, then build

A full build takes 7 to 22 minutes, a preview under a minute. So settle the shape on previews, and run the
full build once.

- **Preview.** `tools/build.py --preview "axisхХ"` writes `build/preview.ttf` with only those characters.
  Draw pictures from it with exactly those characters: any other one comes from a system font and looks
  like a fault. A Cyrillic `о` and a Latin `o` look the same in the command and are different characters.
- **Options.** Most settings of `round_axis.py` can be set for one run through the environment
  (`ROUND_X_OUT=0.25 ... build.py --preview "..."`; new settings should allow it too). Build one preview per
  value, copy each aside under a short name (`A.ttf`, `B.ttf`), and draw them in one picture below today's
  font, in the user's style and in one or two others. Measure each option (width, gap, share of the sharp
  size) so the choices have numbers. Then ask one question: the options, your recommendation first, and
  "something else". Delete the option fonts afterwards.
- **Full build.** `tools/build.py` builds and runs every check. Run it in the background and keep
  working (docs, the check you will need). It refuses a second build, because two would share
  `build/round`; another session working in this folder counts too. If you change a tool while a build
  runs, stop that build and start again, or it ships the old code.
- A feature change does not need new outlines: `tools/build.py --quick`. A kerning or groups change needs the
  full build, because heavy round letters are as wide as the kerning allows.
- `build.py` keeps the build before the last one as `build/previous.ttf`, and the last ten in
  `build/versions/`. After more than one build `previous.ttf` already holds your change: compare against a
  named file in `versions/`.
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
`--style` can be given several times (one row each), `--size` sets the letter size, and
`--features "ss01"` turns a feature on.

For any change to the rounding, also look between the ends: `ROND` 30, 55 and 80 in Black and wide Black.
No check covers those shapes, and a notch there passes every test. Look at the neighbours as well: a
letter that got wider or narrower changes its gaps, so draw it inside words (`axis`, `зяс`), not alone.

Do not trust a home-made measurement until it gives zero for two equal shapes, and compare drawn shapes,
not the boxes a font stores (those include control points). Both mistakes were made here.

## 6. Report

Send the before-and-after picture, then say plainly:

- what changed and in which letters, with the measured numbers;
- which checks ran and that they pass (or what does not);
- what is not verified: styles nobody looked at, estimates, and that no native reader has reviewed
  Ukrainian letters unless one has;
- anything else you changed on the way (a check, a doc).

The font on the public page does not change with a build. It changes when the owner asks for the page to be
updated (`site/tools/refresh.py`, then `publish.py`; often another session owns `site/`). Look at the
changed letters in the new build before passing on such a request.

Update the docs as the table in `AGENTS.md` says: the "Fixed" table in `doc/5-our-font-todo.md`, a row in
`doc/8-fix-log.md`, a decision in `doc/7-decisions.md` if you chose between alternatives. Commit and push only when the user asks.
