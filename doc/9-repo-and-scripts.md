# 9. Repository structure and scripts

Where things are, what each script does, and in which order to run them. Rules for working here are in
[AGENTS.md](../AGENTS.md). Setup is in the [README](../README.md).

## Structure

```
fonts/
├── AGENTS.md                  rules and map for agents and new contributors
├── CLAUDE.md                  makes Claude Code load AGENTS.md
├── README.md                  what the font is, setup, single commands
├── CONTRIBUTING.md            how to help: read, report, change
├── LICENSES.md, LICENSE, AUTHORS.txt   which license covers what, and who made it
├── requirements.txt           Python packages (fontc, fontbakery, fontTools, uharfbuzz)
├── doc/                       knowledge and logs, see doc/README.md
│   ├── data/                  data behind the pages (pair frequencies)
│   └── images/                pictures used by the pages
├── tools/                     scripts, described below
├── robo-round/
│   ├── OFL.txt                the license; it travels with the font
│   ├── reference/             two fonts the checks compare against
│   └── sources/
│       ├── RoboRound.designspace     lists the masters and the axes
│       └── 1A-drawings/
│           ├── Mains/                10 masters, plus 23 slanted ones in Mains/slnt/
│           ├── Duovars/ Trivars/ Quadravars/   37 corner masters (two, three, four axes at once)
│           ├── Parametric Axes/      16 masters for the fine-tuning axes; no kerning
│           └── features/RobotoFlex.fea   OpenType features
├── site/                      the landing page: index.html, assets/ (web fonts), tools/refresh.py and publish.py
├── build/                     generated; ignored by git
└── .claude/skills/fix-font-letters/   working method and compare.py
```

A master is a folder ending in `.ufo`. Inside it: `glyphs/` (one `.glif` file per letter),
`kerning.plist`, `groups.plist`, `fontinfo.plist` (names, metrics) and `lib.plist` (glyph order).
There are 85 masters; 69 have kerning.

## How the font is made

```
sources (sharp masters)
   │   latin_kerning.py      fills Latin and Greek kerning gaps        ┐ these four write
   │   ukrainian.py          ї dots, joined її, kerning near ї, anchors │ into the sources;
   │   cyrillic_kerning.py   Cyrillic kerning from Latin look-alikes    │ run them in
   │   ukrainian_pairs.py    apostrophe pairs and ую, by measurement    ┘ this order
   ▼
round_axis.py   →  build/round/        every master plus its round drawing
fontc           →  build/RoboRound-ROND.ttf
check_*.py      →  build/check-*.txt
```

`tools/build.py` runs the lower half and refuses to start if the upper half is out of date.

## Scripts

All run from the repository root with `.venv\Scripts\python.exe -X utf8`.

### Build

| Script | What it does | Time |
|---|---|---|
| `build.py` | Whole font, then all checks. Keeps the last build as `build/previous.ttf` and the last ten in `build/versions/` | 7 to 23 min |
| `build.py --quick` | Reuses the round outlines; for feature changes only. It stops if kerning or groups changed, because the width of heavy round letters depends on the kerning | about 2 min |
| `build.py --preview "TEXT"` | Small font with only those characters, in `build/preview.ttf`; no checks. Text drawn with it may use only those characters | 30 to 70 s |
| `build.py --check` | Runs the four checks on the current build | under 1 min |
| `tester.py [FONT.ttf]` | Writes `build/tester.html`, the test page (see Pictures). Called by `build.py` | seconds |
| `round_axis.py IN.designspace OUT_DIR [--text ..]` | Writes the build copy with round drawings. Called by `build.py` | 1 to 2 min |

The exit code of `build.py` is 0 only if the build worked and every check passed. fontc prints thousands
of `not a valid group name` warnings; they come from the original data and are harmless. The full log is
`build/fontc.log`.

### Scripts that change the sources

Each one edits `robo-round/sources/` in place, can be run again safely, and has `--check`, which only
reports. Argument: `robo-round\sources\RoboRound.designspace`.

| Script | Writes | Run it again after |
|---|---|---|
| `latin_kerning.py` | Missing and miscalculated Latin and Greek kerning outside Regular | a change to Latin kerning or to Latin letter shapes |
| `ukrainian.py` | Dots of heavy ї and Ї, the joined glyph `yi_yi`, kerning around ї, `top` anchors on vowels | a change to the shape or width of a vowel, of ї, or of a letter that stands next to ї |
| `cyrillic_kerning.py` | Cyrillic kerning groups (`cyr_...`) and their values, taken from Latin | any change to Latin kerning |
| `ukrainian_pairs.py` | Pairs set by measuring the drawings: lowercase letters with the apostrophe, and `ую` ([decision D23](7-decisions.md)) | any of the three above |
| `fix_start_points.py` | The start point of every contour, where it differs from Regular (a twisted shape between masters) | adding or redrawing a glyph. It reads every drawing and takes several minutes, so `build.py` does not run it; `ukrainian.py` must run after it |
| `rename.py "Name" [--version 0.100]` | Family name, version and maker fields in every master | never, unless the name or version changes |

Settings sit at the top of each script as named constants with a comment, for example `RADIUS`, `ARM`, `BAR` (bar thickness) and `OVERSHOOT` (stroke ends)
in `round_axis.py`, `QUOTE` (apostrophe and quote size in heavy styles; `QUOTES` and `LOW_QUOTES` list them), `TRIM` and `TRIM_FROM` (how much closer round letters stand, and from which weight), `STOP_TRIM` (the same for the comma and full stop), `BOWL` (how far the bowl of я follows its leg), `END_SPLIT` and `END_BEND` (the shape of hook ends), `SPLITS` and `SPLIT_FOLLOW` (extra points that keep stroke ends smooth between sharp and round), `AWAY` (a flared side beside a round corner, as at the foot of a), `ARM_OUT` and `NO_CAPS` (the arm of r), `JOIN` (the join of arm and tail in y), `K_OUT` (the upper arm of k), `X_OUT` and `X_EVEN` (how far the strokes of x lie flatter in heavy round styles, and how far they become equal and straight), `CLOSE`, `TIGHT_IN` and `BETWEEN` (room a kerned pair keeps), `QUOTE_DROP` (how low the round apostrophe stands) and `HOLE` (which counters are rounded) in `round_axis.py`, `SET` (kerning chosen by eye) in `latin_kerning.py`, `DOT_GAP` and `MERGED` in `ukrainian.py`, `ROOM` for single pairs that need more space.

Many settings of `round_axis.py` can be set for one run with an environment variable of the same name and the prefix
`ROUND_` (`ROUND_X_OUT=0.25`, `ROUND_ARM_OUT`, `ROUND_SPLITS`, `ROUND_CORRECT=` to leave out the computed drawings of D36 and D37, or `ROUND_CORRECT="wght1000+XOPQ27 wght1000*0.5+YOPQ25"` to name others, ...; search the script for `environ`). That is how
options are built for the owner to choose from: one `--preview` per value, each copied aside, then one picture.
The value in the script is the one that ships.

`ROUND_SHOW="x X"` makes `round_axis.py` print, for every master, how much side room those letters give back and which
kerned pairs hold them. Use it when a round letter stands far from its neighbours in one style.

### Checks

Each takes the built font and prints `all good` or lines starting with `FAIL`.

| Script | Passes when | Compares with |
|---|---|---|
| `check_round.py` | With `ROND` 0 every letter equals Roboto Flex (ї, Ї and five letters with a repaired stacked accent excepted); a round letter passes the sharp one only by the stroke-end overshoot, and gains at most 12% ink | `robo-round/reference/RobotoFlex.ttf` |
| `check_ukrainian.py` | `її` joins and splits as designed; four-dot `її` is readable; stress marks sit over their letters | nothing |
| `check_cyrillic.py` | Open pairs such as `То` are pulled together; no pair gets too close; dots of ї are round and clear of neighbours; 108 styles | nothing |
| `check_latin.py` | Regular is spaced as before; open pairs such as `P.` and `AV` are pulled together everywhere; nothing gets too close; 72 styles | `robo-round/reference/RoboRound-before-latin-kerning.ttf` |

One more check is a report and never fails the build ([decision D22](7-decisions.md)):

| Script | What it lists |
|---|---|
| `check_uniformity.py FONT.ttf` | Uneven kerning in 38 styles and 5,295 pairs: the same shapes kerned differently (K A and К А), pairs that almost touch, pairs pushed too far apart. About 1.5 min |
| `check_uniformity.py FONT.ttf --pair KA` | One pair in every style: kerning, closest distance, share of the gap in "nn". 20 s |
| `check_uniformity.py FONT.ttf --style "wght=600,opsz=144"` | Everything found in one style. 15 s |

**What no check covers.** The shapes between sharp and round (roundness 20 to 80): `check_round.py` passes even
without the extra points of D30, when heavy stroke ends show a notch. Pairs without kerning in the round design.
Look at pictures for both ([page 5](5-our-font-todo.md), still to do).

Known cases that a check accepts are named in the script with a comment (`KNOWN`), and listed on
[page 5](5-our-font-todo.md). General font health: `.venv\Scripts\fontbakery.exe check-opentype build\RoboRound-ROND.ttf`.

### Pictures

**The test page.** Open `build/tester.html` in a browser (double-click it; no server needed). It has a
slider for every axis, style buttons (Regular, Display 600, Black, ...), English and Ukrainian texts, pair
lists, other languages, and five views: text, sizes, nine steps along one axis, a grid of weights and
widths, and every letter between `nn` and `oo`. "Compare with" shows an older version in red, under the
new one or above it: one of the last ten builds, the font before the Latin kerning repair, or the original
Roboto Flex. The address keeps the settings, so a style that shows a problem can be bookmarked.
A preview pane that cannot read the font file next to the page shows a red note. For that case, and to send
the page to someone, `tools\tester.py --embed --out build\tester-one-file.html` writes one file of about
6 MB with the font inside (without the older versions).

`.claude/skills/fix-font-letters/scripts/compare.py` draws any text in one or more fonts at chosen axis
settings and saves a screenshot. It needs Chrome or Edge.

```powershell
.venv\Scripts\python.exe -X utf8 .claude\skills\fix-font-letters\scripts\compare.py --font build\previous.ttf --font build\RoboRound-ROND.ttf --text "її Жк" --base "ROND=100,opsz=14" --style "wght=800,wdth=115" --out build\shot.png
```

Leave out `--style` to get the extremes: heaviest, lightest, narrowest, widest, largest and smallest
optical size, slanted. The pictures in `doc/images/` were made by a one-off script that is not in the
repository; redraw them with `compare.py` or replace that script when they go out of date.

## What is in `build/`

| Path | What |
|---|---|
| `RoboRound-ROND.ttf` | The font |
| `previous.ttf` | The build before the last one |
| `preview.ttf` | The last `--preview` font |
| `versions/` | The last ten builds, named by time. Compare against one of these, not against `previous.ttf`, after more than one build |
| `tester.html` | The test page, written by every build |
| `pictures/` | Pictures and option fonts made while working. Safe to delete |
| `research/` | The web font size research: `woff-size.md`, its pictures and scripts ([decision D31](7-decisions.md)) |
| `round/`, `roundwork/` | Build copy of the masters and fontc's cache. Deleting them makes the next build slower |
| `check-*.txt`, `fontc.log` | Results of the last run |
| `.building` | Present while a build runs |

## The landing page

The public page is served at <https://kpsolo.github.io/robo-round/> from the `gh-pages` branch of this repository,
which `site/tools/publish.py` writes. Its source is in `site/`. A change to `site/` in `main` is not online until
`publish.py` runs. Update the page only when the owner says a build is ready. The page loads
three web font files; see D31 in [doc/7](7-decisions.md).

After a font change the page still shows the old font until `site/tools/refresh.py` and `publish.py` run (commands in
the [README](../README.md)). Look at the changed letters in the new build before asking for a publish: a faulty build
went online once because the warning came after the request.

### Web font size

| Fact | Value |
|---|---|
| Full font, `build/RoboRound-ROND.ttf` | about 5.4 MB; `gvar` (how points move along the axes) is 95% of it |
| Page font: upright, `opsz` 14 to 144 | 847,304 bytes |
| What costs most | `opsz` (two thirds of the 5-axis web font), then `slnt` (one third) |
| What does not help | Splitting by script on a page that shows every script; other storage settings (already optimal) |

Measure a real `.woff2`, do not estimate from the `.ttf`: the project's `.venv` cannot write woff2 (no `brotli`), but
the `uv run ... --with "fonttools[woff]"` command in the README can. A split by script needs Cyrillic together with its
own punctuation, digits and accents, or kerning (`Р.`, `«Т`) and stress marks (`за́мок`) break. The measured options
are in D31 and in `build/research/woff-size.md` (not in git).
