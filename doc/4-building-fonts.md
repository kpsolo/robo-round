# 4. Building a font

## How our font is built

```
sharp masters  ->  round_axis.py  ->  fontc  ->  check_round.py
(edit these)       (adds ROND)        (.ttf)     (tests)
```

Commands are in the [main README](../README.md). Words used on this page:

- **Master:** a complete drawing at one end of an axis, such as thin or black. Everything between is calculated.
- **Axis:** something the reader can adjust, such as weight (`wght`) or roundness (`ROND`).
- **Instance:** a named point on the axes, such as Bold.
- **Anchor:** a point that tells the font where an accent attaches.

## Keep masters compatible

Every master must have, for each letter, the [same contours and points in the same order](https://runebender.org/docs/masters.html), starting at the
same place. If one differs, that letter breaks or the build fails.

- Add or remove a point in **all** masters, never in one.
- With 85 masters, script such changes instead of doing them by hand.
- After an edit, look at in-between weights such as 250 and 550, not only at the ends. [practice]

## Character sets to aim for

Google's [glyph sets](https://github.com/googlefonts/glyphsets/blob/main/GLYPHSETS.md) are a good checklist.

| Set | Covers |
|---|---|
| Cyrillic Core | Ukrainian, Belarusian, Bulgarian, Russian, Serbian, Kazakh and others |
| Cyrillic Plus | Adds Macedonian, Bashkir, Kyrgyz, Mongolian and others |
| Cyrillic Pro | Adds more non-Slavic languages |
| Cyrillic Historical | Old Church Slavonic |

## Features Cyrillic needs

| Feature | For |
|---|---|
| `locl` | Regional forms. See [page 2](2-regional-forms.md) |
| `mark` | Placing stress accents: а́ є́ |
| `ccmp` | Removing the dot of і under an accent |
| `kern` | Pair spacing |
| `case` | Raising « » and dashes next to capitals [practice] |
| `ss01`... | Regional forms again, for apps that ignore language |

## Line height

From the [Google Fonts guide](https://googlefonts.github.io/gf-guide/metrics.html). These are rules for publishing there, and sensible elsewhere:

- Set the values by hand and keep the `hhea` and `typo` values equal, with a line gap of 0.
- Turn on "Use Typo Metrics".
- Total height should be about 120-130% of the font's unit size.
- Do not change them after release: it would shift everyone's layouts.

Check that Ї, Й and Ґ are not cut off on the first line of a text box. [practice]

## Testing

```powershell
.venv\Scripts\fontbakery.exe check-googlefonts build\RoboRound-ROND.ttf
```

Google's guide now uses [Fontspector](https://googlefonts.github.io/gf-guide/qa.html), a newer tool that we have not installed. Fix every FAIL, and read each WARN.

Then test with real text:
1. The [Ukrainian test strings](1-ukrainian.md#test-strings), at 12-16 px as well as large.
2. The thinnest, heaviest, narrowest and widest settings.
3. The same sentence tagged `lang="uk"`, `"bg"` and `"sr"`.
4. A native reader. Ask what feels odd, not whether it is correct.

## Name and license

- Roboto Flex is under the SIL Open Font License. Our version must stay under it, and `OFL.txt` must travel with the font.
- Google Fonts [requires](https://googlefonts.github.io/gf-guide/requirements.html) names in plain letters, without hyphens, and at most 32 characters including the style.
- Before choosing a name, search Google Fonts and the web for it. [practice]
- Our first name, Round Sans, was not unique: a hobby font called ["Round sans"](https://www.fontspace.com/round-sans-font-f31477) exists. Pick a
  more distinctive name before publishing.
