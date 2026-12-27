# fonts

Font sources, edited with [Runebender](https://runebender.org/) and built with [fontc](https://github.com/googlefonts/fontc).

Notes on Ukrainian, regional Cyrillic forms and font building are in [doc](doc/README.md).

## Setup

```powershell
uv venv --python 3.13 .venv
uv pip install --python .venv -r requirements.txt
```

## Editing

Open <https://runebender.org/wasm-editor/> in Chrome or Edge, choose File > Open and
select the font's `sources` folder (not yet tested with a project of this size). Runebender is alpha software: commit before and after each session.

## round-sans

Family name: Round Sans, version 0.100. A rounded variable sans with Latin, Greek and Cyrillic.
Varela Round is a visual reference only; none of its outlines or data are used.

- Base: [Roboto Flex](https://github.com/googlefonts/roboto-flex), commit
  `739e06dc46ebb14cddd88b9768a6c1504d4677f6` (the commit Google Fonts builds from):
  the 85 masters named in `sources/RobotoFlex.designspace`, plus `1A-drawings/features`.
  Added so far: kerning around ї, `top` anchors on Cyrillic vowels,
  a `ccmp` rule for stressed і, a joined `її` with its inner dots merged (stylistic set `ss01` gives four), and kerning for Cyrillic letters. One outline change: rounder dots on ї and Ї in heavy masters.
- License: SIL Open Font License 1.1, see `round-sans/OFL.txt`.
- Axes: `wght` 100-1000, `wdth` 25-151, `opsz` 8-144, `slnt` -10-0, `GRAD` -200-150, and
  the fine-tuning axes `XOPQ`, `YOPQ`, `XTRA`, `YTUC`, `YTLC`, `YTAS`, `YTDE`, `YTFI`.
- Closest axis settings to Varela Round's proportions:
  `opsz` 8, `wght` 323, `wdth` 112, `YTLC` 502, `YTUC` 710, `YTAS` 742, `YTDE` -239, `YTFI` 722.

- Added axis: `ROND` 0-100 (roundness). 0 is the original sharp design, 100 is fully round.

### How rounding works

The masters in `sources` stay sharp; edit those. `tools/round_axis.py` writes a build copy
in `build/round` with a rounded drawing for every master, so never edit files in `build`.
Outer corners are rounded and stroke ends become semicircles; inner corners stay sharp.
The largest corner radius is set by `RADIUS` at the top of the script.

### Build

Quick test with a few characters (well under a minute):

```powershell
.venv\Scripts\python.exe -X utf8 tools\round_axis.py round-sans\sources\RoundSans.designspace build\proto --text "Hnae"
```
```powershell
.venv\Scripts\fontc.exe build\proto\Round.designspace -o build\proto.ttf -b build\protowork
```

Whole font (about nine minutes the first time, about two after that):

```powershell
.venv\Scripts\python.exe -X utf8 tools\round_axis.py round-sans\sources\RoundSans.designspace build\round --jobs 8
```
```powershell
.venv\Scripts\fontc.exe build\round\Round.designspace -o build\RoundSans-ROND.ttf -b build\roundwork
```

Check: `ROND` 0 must equal the official Roboto Flex (except ї and Ї), and rounding must never add ink.

```powershell
.venv\Scripts\python.exe -X utf8 tools\check_round.py build\RoundSans-ROND.ttf PATH\TO\RobotoFlex.ttf
```

Rename the font or change its version, then rebuild:

```powershell
.venv\Scripts\python.exe -X utf8 tools\rename.py round-sans\sources\RoundSans.designspace "Round Sans" --version 0.100
```

Ukrainian spacing and stress marks: `tools/ukrainian.py` writes the dots of heavy ї, the joined її, the kerning
around ї and the accent anchors into the sharp masters. Run it again after changing the shape or width
of a vowel, then rebuild. The check needs only the built font:

```powershell
.venv\Scripts\python.exe -X utf8 tools\ukrainian.py round-sans\sources\RoundSans.designspace
```
```powershell
.venv\Scripts\python.exe -X utf8 tools\check_ukrainian.py build\RoundSans-ROND.ttf
```

Cyrillic kerning: `tools/cyrillic_kerning.py` copies it from the matching Latin letters in the sharp
masters. Run it again after changing Latin kerning, then rebuild. The check needs only the built font:

```powershell
.venv\Scripts\python.exe -X utf8 tools\cyrillic_kerning.py round-sans\sources\RoundSans.designspace
```
```powershell
.venv\Scripts\python.exe -X utf8 tools\check_cyrillic.py build\RoundSans-ROND.ttf
```

fontc prints thousands of `not a valid group name` kerning warnings. They come from the
upstream data; the result was compared with the official Roboto Flex and matched.

## Landing page

A static page in `site/`, set in the font itself. Look at it locally at <http://localhost:8765>:

```powershell
python -m http.server 8765 --directory site
```

After a new font build, refresh the web font, the download, the character list, and the name and version on the page
(needs `build/RoundSans-ROND.ttf`, takes about half a minute):

```powershell
uv run --no-project --python 3.13 --with "fonttools[woff]==4.69.1" --with uharfbuzz==0.57.0 python -X utf8 site/tools/refresh.py
```

The web font keeps `wght`, `wdth`, `opsz`, `slnt` and `ROND`; the download has every axis. The command stops if the web
font shapes text differently from the full one.

The page is public at <https://kpsolo.github.io/round-sans/>, served from a separate public repository,
[kpsolo/round-sans](https://github.com/kpsolo/round-sans), so this one can stay private. Publish the current `site/`:

```powershell
python site/tools/publish.py "What changed"
```
