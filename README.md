# Robo Round

A rounded variable sans with Latin, Greek and Cyrillic, made from [Roboto Flex](https://github.com/googlefonts/roboto-flex).
It adds a roundness axis (`ROND`, from the original sharp design to fully round), keeps the weight, width,
optical size and slant axes of Roboto Flex, and improves Ukrainian: the letter ї, a joined її, stress marks and
Cyrillic kerning. Try it at <https://kpsolo.github.io/robo-round/>.
To help, see [CONTRIBUTING.md](CONTRIBUTING.md).

**Status:** version 0.100, in progress. No native reader has reviewed the Ukrainian letters yet, and not every style
has been judged by eye; [AGENTS.md](AGENTS.md) lists what is not verified, and
[doc/5](doc/5-our-font-todo.md) what is still to do.

**Licenses:** the font is under the SIL Open Font License 1.1, the scripts under MIT, the docs under CC BY 4.0.
Details and credits: [LICENSES.md](LICENSES.md), [AUTHORS.txt](AUTHORS.txt). Robo Round is not made or endorsed by Google.

This repository holds the font sources and everything that builds and checks them. The sources are edited with
[Runebender](https://runebender.org/) or by script, and built with [fontc](https://github.com/googlefonts/fontc).

Rules and a map for anyone working here, people and AI agents: [AGENTS.md](AGENTS.md).
Notes on Ukrainian, regional Cyrillic forms and font building, plus the decision log and fix log, are in [doc](doc/README.md).
What each script does: [doc/9-repo-and-scripts.md](doc/9-repo-and-scripts.md).

## Setup

```powershell
uv venv --python 3.13 .venv
uv pip install --python .venv -r requirements.txt
```

## Editing

Open <https://runebender.org/wasm-editor/> in Chrome or Edge, choose File > Open and
select the font's `sources` folder (not yet tested with a project of this size). Runebender is alpha software: commit before and after each session.

## Robo Round

Family name: Robo Round, version 0.100 (called Round Sans until 29 December 2026). A rounded variable sans with Latin, Greek and Cyrillic.
Varela Round is a visual reference only; none of its outlines or data are used.

- Base: [Roboto Flex](https://github.com/googlefonts/roboto-flex), commit
  `739e06dc46ebb14cddd88b9768a6c1504d4677f6` (the commit Google Fonts builds from):
  the 85 masters named in `sources/RobotoFlex.designspace`, plus `1A-drawings/features`.
  Added so far: kerning around ї, `top` anchors on Cyrillic vowels,
  a `ccmp` rule for stressed і, a joined `її` with its inner dots merged (stylistic set `ss01` gives four), kerning for Cyrillic letters, and repaired Latin and Greek kerning outside Regular. One outline change: rounder dots on ї and Ї in heavy masters.
  The full list is in the [fix log](doc/8-fix-log.md).
- License: SIL Open Font License 1.1, see `robo-round/OFL.txt`.
- Axes: `wght` 100-1000, `wdth` 25-151, `opsz` 8-144, `slnt` -10-0, `GRAD` -200-150, and
  the fine-tuning axes `XOPQ`, `YOPQ`, `XTRA`, `YTUC`, `YTLC`, `YTAS`, `YTDE`, `YTFI`.
- Closest axis settings to Varela Round's proportions:
  `opsz` 8, `wght` 323, `wdth` 112, `YTLC` 502, `YTUC` 710, `YTAS` 742, `YTDE` -239, `YTFI` 722.

- Added axis: `ROND` 0-100 (roundness). 0 is the original sharp design, 100 is fully round.

### How rounding works

The masters in `sources` stay sharp; edit those. `tools/round_axis.py` writes a build copy
in `build/round` with a rounded drawing for every master, so never edit files in `build`.
Outer corners are rounded and stroke ends become semicircles; inner corners stay sharp. In the round version dots become
true ovals of the same size, and the upper arms of К, Ж and Latin K get about the thickness of the lower legs (`ARM`).
The largest corner radius is set by `RADIUS` at the top of the script.

Heavy round letters get a few more changes so they keep their size and stand as close as the sharp ones: a longer arm
for `r` and `k`, flatter strokes for `x`, a narrower bowl for `я`, less side room (decisions D24 to D32 in
[doc/7](doc/7-decisions.md)). Curves beside a rounded corner have one more point, so the shapes between sharp and round
stay smooth (D30).

### Build

One command builds the font and runs every check (7 to 22 minutes, measured in December 2026). `--quick` is for feature
changes only, `--preview "TEXT"` builds a few characters, `--check` only runs the checks:

```powershell
.venv\Scripts\python.exe -X utf8 tools\build.py
```

The single steps, if you need them. Quick test with a few characters (well under a minute):

```powershell
.venv\Scripts\python.exe -X utf8 tools\round_axis.py robo-round\sources\RoboRound.designspace build\proto --text "Hnae"
```
```powershell
.venv\Scripts\fontc.exe build\proto\Round.designspace -o build\proto.ttf -b build\protowork
```

Whole font (these two steps are most of the build time):

```powershell
.venv\Scripts\python.exe -X utf8 tools\round_axis.py robo-round\sources\RoboRound.designspace build\round --jobs 8
```
```powershell
.venv\Scripts\fontc.exe build\round\Round.designspace -o build\RoboRound-ROND.ttf -b build\roundwork
```

Check: `ROND` 0 must equal the official Roboto Flex (except ї and Ї), and rounding should not add ink, apart from the dots and the arms of К and Ж.

```powershell
.venv\Scripts\python.exe -X utf8 tools\check_round.py build\RoboRound-ROND.ttf robo-round\reference\RobotoFlex.ttf
```

Rename the font or change its version, then rebuild:

```powershell
.venv\Scripts\python.exe -X utf8 tools\rename.py robo-round\sources\RoboRound.designspace "Robo Round" --version 0.100
```

Ukrainian spacing and stress marks: `tools/ukrainian.py` writes the dots of heavy ї, the joined її, the kerning
around ї and the accent anchors into the sharp masters. Run it again after changing the shape or width
of a vowel, then rebuild. The check needs only the built font:

```powershell
.venv\Scripts\python.exe -X utf8 tools\ukrainian.py robo-round\sources\RoboRound.designspace
```
```powershell
.venv\Scripts\python.exe -X utf8 tools\check_ukrainian.py build\RoboRound-ROND.ttf
```

Latin and Greek kerning: `tools/latin_kerning.py` fills the gaps that Roboto Flex has outside Regular. Run it before the
Cyrillic script. The check compares with an older build:

```powershell
.venv\Scripts\python.exe -X utf8 tools\latin_kerning.py robo-round\sources\RoboRound.designspace
```
```powershell
.venv\Scripts\python.exe -X utf8 tools\check_latin.py build\RoboRound-ROND.ttf robo-round\reference\RoboRound-before-latin-kerning.ttf
```

Cyrillic kerning: `tools/cyrillic_kerning.py` copies it from the matching Latin letters in the sharp
masters. Run it again after changing Latin kerning, then rebuild. The check needs only the built font:

```powershell
.venv\Scripts\python.exe -X utf8 tools\cyrillic_kerning.py robo-round\sources\RoboRound.designspace
```
```powershell
.venv\Scripts\python.exe -X utf8 tools\check_cyrillic.py build\RoboRound-ROND.ttf
```

For Claude Code there is a skill with the working method for letter fixes: `.claude/skills/fix-font-letters/`.
Its script `scripts/compare.py` draws before-and-after pictures of any text at any axis settings.

fontc prints thousands of `not a valid group name` kerning warnings. They come from the
upstream data; the result was compared with the official Roboto Flex and matched.

## Landing page

A static page in `site/`, set in the font itself. Look at it locally at <http://localhost:8765>:

```powershell
python -m http.server 8765 --directory site
```

After a new font build, refresh the web font, the download, the character list, and the name and version on the page
(needs `build/RoboRound-ROND.ttf`, takes about a minute and a half):

```powershell
uv run --no-project --python 3.13 --with "fonttools[woff]==4.69.1" --with uharfbuzz==0.57.0 python -X utf8 site/tools/refresh.py
```

It writes three web fonts; the download has every axis:

| File | Holds | Loaded |
|---|---|---|
| `webfont.woff2` | `wght`, `wdth`, `ROND`, `opsz` from 14 to 144, upright | With the page |
| `webfont-slanted.woff2` | The same at slant -10 | When a visitor turns on "Slanted" |
| `webfont-full.woff2` | The same with all of `opsz` and `slnt` | When the slant slider moves, or the optical size slider goes down |

The command stops if a web font shapes text differently from the full one.

`publish.py` sends the current `site/` (without `site/tools/`) to the `gh-pages` branch of
[kpsolo/robo-round](https://github.com/kpsolo/robo-round), which GitHub Pages serves at
<https://kpsolo.github.io/robo-round/>. Nothing is published until you run it:

```powershell
python site/tools/publish.py "What changed"
```

The first run creates the branch. Then choose it once in the repository settings, under Pages. When the new page is
online, turn the old address (`kpsolo/round-sans`) into a redirect. This removes the old page from that repository:

```powershell
python site/tools/publish.py --redirect
```
