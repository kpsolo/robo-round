# Guide for agents working in this repository

Read this first. It applies to any AI agent or new contributor. Details live in the linked pages;
this page holds the rules and the map.

## What this is

Sources of variable fonts, edited with [Runebender](https://runebender.org/) and built with
[fontc](https://github.com/googlefonts/fontc). The first font is **Robo Round** (called Round Sans until 2026-12-29): Roboto Flex with an
added roundness axis (`ROND`) and Ukrainian improvements. The repository is public, at
<https://github.com/kpsolo/robo-round>; licenses are in [LICENSES.md](LICENSES.md). The landing page is served from
the `gh-pages` branch of the same repository, at <https://kpsolo.github.io/robo-round/>.

Pictures of other people's fonts, kept for comparison, are not in this repository and must never be added to it:
the owner keeps them in a private repository that includes this one as a submodule.

## Map

| Path | What it holds |
|---|---|
| `robo-round/sources/` | The font: `RoboRound.designspace` and 85 masters (UFO folders) under `1A-drawings/`. Edit here |
| `robo-round/sources/1A-drawings/features/RobotoFlex.fea` | OpenType features (`liga`, `ss01`, `locl`, `ccmp`, ...) |
| `robo-round/reference/` | Two fonts the checks compare against. Do not change them |
| `tools/` | Scripts that change the sources, build the font and check it. See [doc/9](doc/9-repo-and-scripts.md) |
| `build/` | Everything generated. Ignored by git. Never edit it |
| `doc/` | Knowledge and logs. Start at [doc/README.md](doc/README.md) |
| `site/` | Source of the landing page and its tools. Another session edits it in its own working copy; see [doc/9](doc/9-repo-and-scripts.md) |
| `.claude/skills/fix-font-letters/` | Working method for letter fixes, with a picture-comparison script |

File names still say `RobotoFlex_...`; the designspace and the tools rely on them. Do not rename them.

## Commands

Run from the repository root. Python is `.venv\Scripts\python.exe -X utf8` (setup is in the [README](README.md)).

| Goal | Command | Time |
|---|---|---|
| Build everything and check it | `tools\build.py` | 7 to 22 min |
| Rebuild after a feature change only (it stops if kerning or groups changed) | `tools\build.py --quick` | about 2 min |
| Try a shape change on a few letters | `tools\build.py --preview "їЖк"` | 30 to 70 s |
| Run only the checks | `tools\build.py --check` | under 1 min |
| Try every axis by hand, compare with older builds | open `build\tester.html` in a browser | written by every build |
| Find contours that start at different points in different masters | `tools\fix_start_points.py robo-round\sources\RoboRound.designspace --check` | several minutes |
| List uneven kerning (a report, not a gate) | `tools\check_uniformity.py build\RoboRound-ROND.ttf` | about 1.5 min |
| One pair in every style | `tools\check_uniformity.py build\RoboRound-ROND.ttf --pair KA` | 20 s |
| Before-and-after picture | `.claude\skills\fix-font-letters\scripts\compare.py --font build\previous.ttf --font build\RoboRound-ROND.ttf --text "..." --out shot.png` | seconds |

A full build belongs in the background. Never run two builds at once; `build.py` refuses a second one.

## Rules

1. **Change all masters the same way, with a script.** A letter is about 85 drawings. Each must keep the
   same points in the same order, or the font cannot interpolate. Put the change in `tools/`, make it safe
   to run again, and give it `--check` (report only).
2. **Edit `robo-round/sources/`, never `build/`.** The round drawings are generated at build time by
   `tools/round_axis.py`. A shape problem that shows only when round is fixed in that script.
3. **Keep what is good.** Regular (the default master) and the sharp design (`ROND` 0) stay equal to the
   original Roboto Flex unless a change is meant for them. `check_round.py` tests this.
4. **Generated data has an order:** `latin_kerning.py`, `ukrainian.py`, `cyrillic_kerning.py`,
   `ukrainian_pairs.py`, then the build. After changing one, run the ones after it. `build.py` stops if any is out of date.
5. **Measure, then look.** Run all checks, then render the result and look at it in the user's style and
   in the extremes. A passing check only covers what someone thought to measure. No check covers the shapes
   between sharp and round: for a change to the rounding, look at roundness 30, 55 and 80 in heavy styles too.
6. **A failing check is a question.** Find out whether the font or the check is wrong before changing
   either. Never loosen a limit just to pass. Real limits that stay are named in the check and listed
   in [doc/5](doc/5-our-font-todo.md).
7. **Ask when a request is unclear.** For a marked-up screenshot, send an enlarged render and offer
   concrete choices. A wrong guess costs a full rebuild. When the amount is a matter of taste, build two or
   three previews and let the owner pick from one picture (the skill says how).
8. **Commit and push only when asked.** Every push is public. Nothing on the landing page changes
   without the owner's yes.
9. **License.** The font stays under the SIL Open Font License. Keep the original copyright and designer
   credit, keep `OFL.txt` with the font, and do not use the name Roboto for it (a trademark of Google). Scripts
   are under MIT and docs under CC BY 4.0; see [LICENSES.md](LICENSES.md). Add only files that may be published
   under these licenses.

## Keep the docs current

Part of every change, not a later task:

| When you | Update |
|---|---|
| fix something in the font | the "Fixed" table in [doc/5](doc/5-our-font-todo.md) and a row in [doc/8](doc/8-fix-log.md) |
| find a limit you cannot fix | "Known limits" or "Still to do" in [doc/5](doc/5-our-font-todo.md) |
| choose between real alternatives | an entry in [doc/7](doc/7-decisions.md), with the reason |
| learn something the hard way | "Lessons" in [doc/8](doc/8-fix-log.md) |
| add or change a script or command | [doc/9](doc/9-repo-and-scripts.md), this page, and the README if setup changed |

Write in short, plain sentences. State numbers you measured, and mark a point `[practice]` or
`[opinion]` when it is not measured or sourced (see [doc/README.md](doc/README.md)).

## Not verified yet

- No native reader has reviewed the Ukrainian letters.
- The font has not been opened in Runebender at full size, or tested in design apps such as Figma.
- Estimated kerning values passed the checks, but nobody has judged every style by eye.
- German and Turkish have every letter and mark (checked 2026-12-28). The kerning of their accented pairs was not
  looked at, and no native reader has seen them.
- The landing page was not tried in real Safari or on a physical phone.
- The name Robo Round was checked on 2026-12-29 with two web searches and a GitHub search only: no font has exactly this
  name; a paid display font "SS-Robo Rounded" and a GitHub project "Roboto-Round" come close. No trademark search was made.
