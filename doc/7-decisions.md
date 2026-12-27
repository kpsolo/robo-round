# 7. Decisions

Why the project is the way it is. Add an entry whenever you choose between real alternatives, so the
next person does not reopen a settled question without new facts. Newest entries go at the end of
their section. All entries so far are from 27 December 2026.

Each entry: the decision, the reason, and what was rejected.

## Foundations

### D1. A modified Roboto Flex, not a new design
- **Decision:** Round Sans starts from [Roboto Flex](https://github.com/googlefonts/roboto-flex) at commit
  `739e06dc`, the one Google Fonts builds from.
- **Why:** the owner wanted a popular free variable font with solid architecture, many axes and Cyrillic.
  Roboto Flex has 13 axes, Latin, Greek and Cyrillic, and the SIL Open Font License allows changed versions.
- **Rejected:** drawing from scratch (years of work), and building on Varela Round (one weight, no Cyrillic).

### D2. Varela Round is a visual reference only
- **Decision:** none of its outlines or data are used. The README lists the axis settings that come
  closest to its proportions.
- **Why:** it sets the look the owner likes, and it keeps the license story simple: one source font.

### D3. UFO sources, Runebender to edit, fontc to build
- **Decision:** sources stay in UFO + designspace, the format Runebender and fontc both read.
- **Why:** plain text files work with git and can be changed by scripts.
- **Limit:** Runebender has not been tried on a project of this size yet.

### D4. Every change is a script in `tools/`
- **Decision:** no hand edits across masters. Scripts are safe to run again and have `--check`.
- **Why:** 85 masters must stay compatible, and a script can be reviewed, rerun after upstream changes,
  and corrected. A hand edit in 85 files cannot.
- **Rejected:** editing the default master and copying the difference by hand.

### D5. One build command that also checks
- **Decision:** `tools/build.py` builds, keeps the previous build, runs all four checks, and refuses to
  start while another build runs or while generated data is out of date.
- **Why:** each of those was a real mistake in this project. See the lessons in [the fix log](8-fix-log.md#lessons).

### D6. Reference fonts are committed
- **Decision:** the original Roboto Flex and one early build of ours live in `round-sans/reference/`.
- **Why:** two checks need them. They used to sit in a temporary folder that the system may delete.
- **Cost:** about 5 MB in the repository.

## The roundness axis

### D7. `ROND` is generated at build time; sources stay sharp
- **Decision:** `tools/round_axis.py` writes a round drawing for every master into `build/round`.
  `ROND` 0 is the original design, 100 is fully round.
- **Why:** nobody can draw about 900 round glyphs in 85 masters by hand, and a generated axis lets a check
  prove that `ROND` 0 still equals Roboto Flex.
- **Rejected:** hand-drawn round masters, and an outline filter that swells or shrinks strokes (it changes weight).

### D8. Only outer corners are rounded
- **Decision:** outer corners get an arc, stroke ends become half circles, inner corners stay sharp.
  The radius is at most 0.55 of the stem (`RADIUS`).
- **Why:** rounding inner corners fills the joins with ink and makes text blotchy at small sizes. [practice]

### D9. The round version may redraw three things
- **Decision:** in the round drawing only: sharp corners get more curve points, the upper arms of К, Ж and
  Latin K become 94% of the stem (`ARM`), and dots become true ovals of the same width and height.
- **Why:** a flat cut hides a thin arm, and a round end shows it as a small blob. The original dots are
  slightly square, which reads as a mistake next to round stroke ends.
- **Rejected:** thickening the arms in the sharp sources (it would break D7's promise), and turning dots
  into perfect circles (heavy dots are wider than tall, so circles moved the period off the baseline).

### D19. Thicker bars in the round version, taken from the thin-stroke master
- **Decision:** in the round drawing, letters and digits take a share of the difference between the default
  master and the thickest master of the thin-stroke axis (`YOPQ` 135). The share is set per master so that
  the bars of B reach 83% of its stem (`BAR`); the waist of B-like letters is then raised to 90% of the
  outer bars (`MIDDLE`). A counter may lose 15% of its height, and 10% more for the waist if it is taller
  than the stem. The owner chose 83% and "middle bar slightly thinner" from pictures on 2026-12-27.
- **Why:** a round end makes a stroke look lighter. In bold display styles the bars were 72% of the stem
  and the middle bar 58%. The thin-stroke master is the designers' own drawing of thicker bars, so every
  letter follows it. It also thickens the thin parts of curves and diagonals, which suits a font that
  should look like Varela Round.
- **Rejected:** changing the sharp sources (D7); setting the `YOPQ` axis on the page (one value does not
  suit all weights); punctuation, symbols and accents (the slash got thicker and came too close to `o` in
  condensed Black, which `check_latin.py` caught).

### D20. Round ends that stand on a line pass it
- **Decision:** in the round drawing, an end that stands on a line of the text (foot or top of a stem or
  leg, the foot of `a`) moves straight out by 0.215 of its radius, and by at most 0.8 of the overshoot of
  `o`. An end that faces a dot takes at most 10% of the gap. Ends that point sideways stay.
- **Why:** a round end touches the line in one point, so `l` looked shorter than `o`. 0.215 of the radius
  gives the round end the area of the flat one. Nunito and Varela Round do the same: their stems pass the
  line by 0.5 to 1.0 of the overshoot of `o`. The owner asked for it ("rounding cut some height") and
  then narrowed it ("we don't need to fix all").
- **Rejected:** all ends (arms and hooks grew sideways for no gain in height); sliding a slanted leg along
  its stroke (`KA` came 20 units closer); the hook of `t` and the foot of `Л` (`ЕЛ` fell from 12 to 2
  units at weight 600, display size).

## Ukrainian and Cyrillic

### D10. Ukrainian first
- **Decision:** Ukrainian problems are fixed before other languages. Bulgarian and Serbian forms exist in
  the sources but stay switched off for now.
- **Why:** the owner's priority.

### D11. Kern by how often pairs occur
- **Decision:** the order of kerning work follows the frequency research on [page 6](6-letter-frequency.md).
- **Why:** time spent on a pair should match how often readers meet it.

### D12. Cyrillic kerning comes from the Latin letters of the same shape
- **Decision:** `tools/cyrillic_kerning.py` gives each Cyrillic group the values of its Latin look-alike.
  `АУ` is not kerned, and `Т»` gets half the Latin value.
- **Why:** Roboto Flex has no Cyrillic kerning at all. Copying from the same shapes keeps both scripts
  consistent. У has a tail at the bottom left that Latin Y lacks, so the copied value made it hit А.
- **Rejected:** changing the spacing of т. It was suspected first, but it matches four well-made fonts.

### D13. Bold ї follows Fixel
- **Decision:** in heavy masters the dots of ї and Ї are nearly round, may hang over the sides of the
  stem, and keep a gap of at least 0.13 of the letter's width. Regular is unchanged.
- **Why:** the original squeezed them into tall narrow ovals to fit the narrow letter. Fixel, a
  Ukrainian-made font the owner named as reference, lets them hang over instead.
- **Limit:** masters without kerning keep their dot positions; nothing could make room for wider dots there.

### D14. `її` is joined by default, with the inner dots merged
- **Decision:** the pair is one glyph (`yi_yi`) with three marks: a dot, a wider merged shape (1.6 dots
  wide), a dot. Stylistic set `ss01` gives four dots.
- **Why:** four heavy dots in a row cannot be told apart. The owner asked for a ligature with a four-dot
  option, and then corrected the first version: the inner dots must merge, not have one removed.
- **Details:** it uses `liga`, so it switches off with letter spacing. It is not used before a stress mark,
  so the mark lands on the right letter. `ЇЇ`, `Її` and `ії` keep all dots.

## Latin kerning

### D15. Repair the gaps, keep the originals
- **Decision:** `tools/latin_kerning.py` fills only pairs that are missing or miscalculated outside
  Regular. An added value is never stronger than Regular, and is weakened where the drawings show the
  letters would come closer than a quarter of the gap in "nn".
- **Why:** Roboto Flex masters lack about 485 of Regular's 710 pairs, and the compiler reads a missing pair
  as 0. Nine corner masters were calculated from those gaps and push pairs apart. The original values that
  exist, including hand-set ones at display size, are the designers' work and stay.
- **Rejected:** copying Regular's values to every master unchanged (heavy letters already sit closer).

### D21. A few kerning values are set by eye
- **Decision:** `SET` in `tools/latin_kerning.py` holds values the owner chose from pictures. The first:
  K before A in the Bold display master is +5, not +60, which gives +30 at weight 600 (chosen 2026-12-27
  from four options). The +80 of the weight 400 display master stays.
- **Why:** with +60 the pair stood 186 units apart in Bold display, wider than the gap in "nn" (156).
  At weight 400 it stands 81 apart, so only the Bold master was out of line.
- **Rejected:** no push at all (the feet almost touch at display size).

### D23. Apostrophe pairs are measured, and the apostrophe is smaller in heavy round styles
- **Decision:** `tools/ukrainian_pairs.py` kerns every lowercase letter against the apostrophe so that the
  pair stands as far apart as in Regular, in gaps of "nn". It only pulls, by at most 45% of the apostrophe's
  width, and never nearer than 0.25 gaps. In the round drawing the apostrophe and the curly quotes are
  scaled towards their top: 100% at the Regular stem, 72% from the stem of weight 800 (`QUOTE`). The owner
  chose 72% from three pictures on 2026-12-27.
- **Why:** bold letters stand closer together, but the apostrophe had the same kerning in every weight, so
  it stood 1.06 gaps from `д` in Black against 0.87 in Regular. Fixel pulls it in the same way.
- **Rejected:** shrinking only the apostrophe (’ and ” would differ in English text); changing the sharp
  sources (D7); pulling `ку` together to even out `кую` (the sharp tips of к and у would touch, and
  `check_cyrillic.py` failed in 36 styles), so only `ую` is pushed apart.

### D22. The uniformity check reports, it does not fail the build
- **Decision:** `tools/check_uniformity.py` compares the font with itself and lists uneven kerning. It is
  not one of the four checks of `build.py`; its exit code is 0 unless `--strict` is given.
- **Why:** it finds about 990 things, most of them inherited from the original display sizes. A gate that
  always fails teaches people to ignore it. Fix a group, then move it into a failing check.

## Name, license, publishing

### D16. The font is called Round Sans, version 0.100
- **Decision:** new family name and version in all masters. Google is no longer named as the maker and
  the Roboto trademark line is gone. The original copyright, the designer credit and the license stay.
- **Why:** with the old name an installed copy clashed with the real Roboto Flex, and a changed font must
  not look like Google's release.
- **Open:** the name is not unique. A hobby font called "Round sans" exists. Rename before a public release.

### D17. The landing page lives in its own public repository
- **Decision:** `kpsolo/round-sans` holds only the page, the web font, the license and credits, and is
  served by GitHub Pages. This repository stays private.
- **Why:** GitHub Pages sites are public, and serving one from a private repository needs a paid plan.
- **Rule:** the page is updated only when the owner says a build is ready.

### D18. Work lands on `main`; commit and push on request
- **Decision:** the first work went to a branch, `round-sans`, and was merged at the owner's request.
  Later work is committed to `main` when the owner asks.
