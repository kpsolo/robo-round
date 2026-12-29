# 7. Decisions

Why the project is the way it is. Add an entry whenever you choose between real alternatives, so the
next person does not reopen a settled question without new facts. Newest entries go at the end of
their section. All entries so far are from 27 December 2026.

Each entry: the decision, the reason, and what was rejected.

## Foundations

### D1. A modified Roboto Flex, not a new design
- **Decision:** the font starts from [Roboto Flex](https://github.com/googlefonts/roboto-flex) at commit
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
- **Decision:** the original Roboto Flex and one early build of ours live in `robo-round/reference/`.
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
  chose 72% from three pictures on 2026-12-27. The low quotes „ and ‚ follow, scaled towards the baseline
  (`LOW_QUOTES`), because „ next to a smaller “ looked like two fonts. The comma keeps its size.
- **Why:** bold letters stand closer together, but the apostrophe had the same kerning in every weight, so
  it stood 1.06 gaps from `д` in Black against 0.87 in Regular. Fixel pulls it in the same way.
- **Rejected:** shrinking only the apostrophe (’ and ” would differ in English text); changing the sharp
  sources (D7); pulling `ку` together to even out `кую` (the sharp tips of к and у would touch, and
  `check_cyrillic.py` failed in 36 styles), so only `ую` is pushed apart.

### D24. Heavy round letters give back the side room that rounding opened
- **Decision:** in the round drawing a letter is moved and its advance reduced by 80% (`TRIM`) of the distance
  between its sharp and its round outline on each side. The share grows with weight like the quote size: 0 at
  the Regular stem, full from the stem of weight 800. Accented letters take the values of their letter.
  The owner chose 80% from pictures of 50%, 80% and 100% on 2026-12-27. Later the same day the start moved
  below Regular (`TRIM_FROM` 0.03 of the em), so Regular gives back 46% of the full share, and the marks
  `, . ; : …` give back half of their left side room in every weight (`STOP_TRIM`): the owner marked `к,`,
  `а,` and `я.` as too wide at Regular and chose the strongest of three pictures.
- **Why:** rounding takes the tip off a diagonal end. In Black the leg of K ends 197 units further left, so
  `K,` stood 378 units apart against 314 for `H,`, and `жж` in Black display had a wide gap where the sharp
  letters touch.
- **Rejected:** kerning. It is shared by the sharp and the round design, and the sharp `ж` already touch, so
  no pull was possible there. Separate kerning for the round design would need 85 more full masters.
- **Guard:** the first build failed both spacing checks in 11 styles (`Kg` 5% of `nn` in bold slanted display,
  `RY` 3% in wide Black). Kerning tucks such pairs together for the sharp tips. Now every kerned pair keeps
  0.3 of the gap in `nn` (`CLOSE`; the checks ask for 0.2), and a neighbour of ї 20 units, kerned or not; the
  two sides involved give back less. One tight pair holds a whole side in that master. Punctuation counts as
  a neighbour (`k–`, `x–` failed without it).
- **Between masters:** at opsz 144, weight 700, width 25 the kerning of `ОУ` is -44 against -15 and -17 at the
  masters around it, so pairs came within 6% of `нн` there. Two narrow rules: condensed display masters count
  every pair as tightly kerned as in the tightest display master (`TIGHT_IN`), and the weight 700 display
  master gives back at most the mean of its lighter and heavier neighbour (`BETWEEN`).
- **Tried and dropped:** the tightest kerning of all masters, for all masters. It cancelled nearly every change.
- **Cost:** these letters are narrower when round, so a line can reflow when roundness changes.

### D25. Small counters lose their corners in the round drawing
- **Decision:** a counter with corners that is smaller than 1.2 stems is rounded, fully below 0.6 stems
  (`HOLE`, `HOLE_ROUND`). A drawn hole (я, R) has its corners rounded. A counter left between overlapping
  shapes (д, Д, A) gets a small patch in each corner; in the sharp drawing the patch has no size.
- **Why:** in Black display the counter of `д` was a sharp box next to the round dot counters of `о` and `а`.
- **Rejected:** merging the overlapping shapes, which would change the point structure of 85 masters.

### D26. The round apostrophe stands lower
- **Decision:** in the round design the apostrophe and the raised quotes (’ ‘ ” “ ʼ) shrink towards their
  lower end, not their top, and stand 120 units lower in every weight, Regular included (`QUOTE_DROP`,
  `QUOTE_ANCHOR`). The owner chose 120 from pictures of 0, 60 and 120 on 2026-12-27.
- **Why:** shrinking towards the top lifted the lower end in bold, so the mark floated above the small letters.
- **Kerning:** `ukrainian_pairs.py` measures each apostrophe pair at the drawn and at the lower place and takes
  the nearer one, because kerning is shared (`’я` in Black display came within 17% of `нн` before).
- **Not changed:** the sharp design, and the straight quote `'`.

### D27. The bowl of я follows its leg
- **Decision:** in the round drawing the bowl of `я` and `Я` is scaled towards the stem until its edge has moved
  in as far as rounding shortened the leg (`BOWL` 1.0, `BOWLS`). The change fades out over the bar under the
  counter. The owner chose the full amount over half from pictures on 2026-12-27.
- **Why:** the rounded leg ends further right, so in Black the bowl overhung it and the letter looked top-heavy.
- **Rejected:** a longer leg, which would undo the rounding at its end.

### D28. A stroke end that points sideways is a round cap
- **Decision:** the two corners of a hook or tail end share the cut between them half way between "the same
  radius" and "the same length" (`END_SPLIT` 0.5), and their cuts may follow the side round a bend of 110°
  instead of 60° (`END_BEND`). Ends that stand on a line are unchanged, and so are punctuation and quotes: the tail of a comma stays thin. Corners from 30° are rounded (`CORNER`).
  The owner saw two rounds of pictures on 2026-12-27 and chose the rounder one.
- **Why:** the inner side of a short hook is one tight curve, so the inner corner got a small radius and the
  outer one a large one, and the end looked like a beak.
- **Rejected:** half the cut for each corner (`END_SPLIT` 1), which made the arms of `r` and `f` straight.
- **Exception:** `r`, see D29.

### D29. The arm of round r is longer in heavy weights
- **Decision:** in the round drawing the arm of `r` is stretched away from the stem by 40% of its length from
  weight 800 up (`ARM_OUT`, growing from Regular), and the advance grows by the same amount. `r` is left out of
  the round caps of D28 (`NO_CAPS`). The owner chose 80% from pictures of 80%, 110% and 140% on 2026-12-27, then 60% from pictures of 80%, 60%, 45% and 30% in the word "shared" on 2026-12-28, then 40% from pictures of 60%, 45%, 40% and 35% in wide Black, wide Bold and Black on 2026-12-29 (round `r` in wide Black: 1097 units at 60%, 1027 at 40%; sharp 889): at 80% the arm looked too long in text.
- **Why:** in Black the arm is 227 units long and 342 thick, also in the sharp design, so any round end ate
  the whole arm: the cap of D28 made it a pointed wedge. A first try that only gave back what rounding took
  changed nothing, because rounding took almost nothing.
- **Cost:** round `r` is wider than sharp `r` in heavy weights.

### D22. The uniformity check reports, it does not fail the build
- **Decision:** `tools/check_uniformity.py` compares the font with itself and lists uneven kerning. It is
  not one of the four checks of `build.py`; its exit code is 0 unless `--strict` is given.
- **Why:** it finds about 990 things, most of them inherited from the original display sizes. A gate that
  always fails teaches people to ignore it. Fix a group, then move it into a failing check.

### D30. Stroke ends stay smooth between sharp and round
- **Decision:** curves next to a rounded corner get one more point (`SPLITS` = 3 curves on each side). In the round
  drawing each curve that the cut covers becomes the part of the arc with the same turn, and the curve where the
  cut ends is split at that place. In the sharp drawing the point lies 60% of the way from the middle of the
  curve to that place (`SPLIT_FOLLOW`).
- **Why:** a font shows the shapes between sharp and round by moving every point in a straight line. The cut of a
  round end may follow a curved side for up to 110 degrees (D28). The sharp points all sat in the corner, so in
  between the side and the cap met at an angle: a notch and a knob at roundness 20 to 80.
- **Alternatives:** (1) a third set of drawings at roundness 50: it only halves the fault and adds about half of
  all round data. (2) A shorter cut (`END_BEND`): it gives up the round ends the owner chose. (3) The extra point
  in the middle of the curve in every master: the sharp design stays exact, but the round end got flat spots.
- **Cost, measured:** the font file grew from 4,473,252 to 5,374,480 bytes (20%). With the point at the exact place
  (`SPLIT_FOLLOW` 1) the sharp design moved by up to 2.6 units between masters, because the place differs from
  master to master; that failed `check_round.py` for `З`, `Ҙ`, `₡` at slant -10, weight 700. At 0.6 the largest
  difference measured is 0.8 units and the check passes.

### D32. The strokes of round x lie flatter in heavy styles
- **Decision:** in heavy round masters each stroke of `x` and `X` is turned about its own middle and widened so its
  thickness stays. Its ends move out by 60% of what rounding took off that side of the letter (`X_OUT`); the tool
  rounds the letter once to measure that, then again. `х`, `Х` and `Χ` are made from them. The owner chose the
  amount from three pictures on 2026-12-29.
- **Why:** rounding cuts the pointed corner of each arm, and the round cap must stay inside the height. Round `x` was 25%
  narrower than sharp `x` in wide Black (1334 to 1000 units) and looked pinched beside `a` and `s`.
- **Alternatives, measured in wide Black:** the chosen amount gives 1150 units (86% of sharp); more gives 1237 (93%)
  with strokes at about 45 degrees; still more gives 1329 (100%), and the letter starts to look like a multiplication
  sign. Stretching the whole letter sideways makes the strokes thicker (lesson in doc/8).
- **Equal, straight strokes:** in Black one stroke of `x` is a third thicker than the other, and the thinner one is drawn in
  two shifted halves, so that it seems to run straight through the thick one. With round ends the four lobes then differ
  in size and place, and the letter seemed to lean. In heavy round masters both strokes get the mean thickness and each
  becomes one straight band (`X_EVEN`). The loss is measured after that step.
- **Display Black:** the owner found `x` still small there, saw three widths (79%, 84% and 88% of sharp) and kept the
  rule of the text styles (79%) on 2026-12-29. A wider `x` would not stand closer: see the known limit in doc/5.
- **The master between two others:** display Bold (`opsz144_wght700`) gets the mean strength of display Regular and display
  Black, as it does for side room (`BETWEEN`). At full strength its change reached condensed display Bold, which has no
  master of its own: `x` was 93% of sharp there and `ox` 11 units apart. Now 88% and 23 units.
- **Rejected rule:** the pictures were made with ends moved out by 15% of half the letter's width. That is the same in
  wide Black, but in condensed display Bold, where rounding takes little, it made round `Х` wider than sharp `Х`
  (104%) and put it 9 units from the dots of `ї`; `check_cyrillic.py` failed. A share of the loss cannot do that.
- **Limits:** the sharp design and Regular do not change. `v`, `y`, `k`, `V`, `A` lose 11 to 16% and stay as they are.
  `ҳ`, `Ҳ`, `ӿ`, `Ӿ` are drawn apart and keep the old shape (doc/5, still to do).

## Name, license, publishing

### D16. The font is called Round Sans, version 0.100 (renamed in D33)
- **Decision:** new family name and version in all masters. Google is no longer named as the maker and
  the Roboto trademark line is gone. The original copyright, the designer credit and the license stay.
- **Why:** with the old name an installed copy clashed with the real Roboto Flex, and a changed font must
  not look like Google's release.
- **Open:** the name is not unique. A hobby font called "Round sans" exists. Rename before a public release.

### D17. The landing page lives in its own public repository
- **Decision:** `kpsolo/round-sans` holds only the page, the web font, the license and credits, and is
  served by GitHub Pages. This repository stays private. (Changed on 2026-12-29: see D33.)
- **Why:** GitHub Pages sites are public, and serving one from a private repository needs a paid plan.
- **Rule:** the page is updated only when the owner says a build is ready.

### D18. Work lands on `main`; commit and push on request
- **Decision:** the first work went to a branch, `round-sans`, and was merged at the owner's request.
  Later work is committed to `main` when the owner asks.

### D33. The font is called Robo Round and gets a public repository
- **Decision:** on 2026-12-29 the owner renamed the font to Robo Round and chose to open the sources. The folder is
  `robo-round/`, the designspace `RoboRound.designspace`, the built font `build/RoboRound-ROND.ttf`. A new public
  repository holds everything except `doc/references/` (pictures of another font, not ours to publish), with the
  history copied without those files. The private repository keeps the references and includes the public one as a
  submodule.
- **Licenses:** the font stays under the SIL Open Font License 1.1 (`robo-round/OFL.txt`). Scripts are under the MIT
  License (`LICENSE`), docs and pictures under CC BY 4.0; `LICENSES.md` says which covers what. The owner chose
  these. The pair counts taken from the BrUK corpus keep that corpus's license, CC BY-NC-SA 4.0.
- **Name:** the owner first proposed Roboto Round. The original font says "Roboto is a trademark of Google", so the
  word stays out of the name (rule 9); the description still says the font is a modified Roboto Flex. Round Sans was
  not unique (D16).
- **Not verified:** the name was checked with two web searches and a GitHub search only. No trademark search was made.
- **The old page:** the first page lived in its own repository, `kpsolo/round-sans`. The owner archived that
  repository and took its page offline on 2026-12-29 instead of leaving a redirect, so the old address stops working.
- **Commit e-mail:** the author's address stays in the history. The same address is already public in other
  repositories of the account; the owner made that the condition.

### D34. Faults of the original that twist a shape are repaired, also in the sharp design
- **Decision:** where a contour of Roboto Flex starts at another corner in some masters, we give it the start point of
  Regular (`tools/fix_start_points.py`). This changes the sharp design (`ROND` 0) in the styles between those masters.
- **Why:** rule 3 keeps the sharp design equal to the original, but here the original is plainly broken: the stem of `ї`
  is a wedge at weight 324, width 25, optical size 8. The master drawings themselves keep their shape; only the
  styles in between change. Four grade masters had wrong values from the same cause and are corrected by moving the
  grade change to the right corners, which is arithmetic, not redrawing.
- **Limit:** the test for a shifted start compares each contour with Regular in a unit box. It cannot see two contours
  stored in a different order, or a start shifted on a shape that looks the same after the shift. Not reported upstream yet.

### D35. The page shows all 14 axes, nine of them under a spoiler
- **Decision:** on 2026-12-29 the owner asked for every axis in "Try it". Grade and the eight fine-tuning axes are in a
  closed block. Opening it loads a fourth web font with all axes (2,495,988 bytes); the other files stay as they are.
- **Why:** the first load stays at 0.85 MB, and a visitor who only moves slant or optical size still loads 1.83 MB.
- **Alternatives, measured:** all axes in the third file instead of a fourth (every visitor who moves slant would load
  2.50 MB); all axes without grade (2,035,076), which would not be every axis.
- **Not verified:** real Safari and a physical phone. Checked in Chrome, Edge and Firefox. WebKit on Windows does not
  draw changed letter shapes, so it cannot show the axes that change only heights.

### D36. Heavy weight with thinned stems gets its own round drawing
(Extended by D37.)
- **Decision:** the round design has a correction where weight is 1000 and `XOPQ` is 27 (`CORRECT` in `round_axis.py`).
  The shape there is not drawn by anyone: it is the heavy master plus the `XOPQ` master minus Regular, which is what
  the font shows at that point. It is rounded like any master, by its real stem thickness. Chosen by the owner on
  2026-12-29 over correcting `r` only, or recording a limit.
- **Why:** every heavy-weight change of the round design (long arm of `r`, wider `x`, closer spacing, smaller quotes)
  is tied to the weight axis. With the stems thinned again by `XOPQ` those changes stayed and looked wrong.
- **Cost:** one more round drawing of every changed glyph in the font file.
- **Limits:** exact only at that corner. Between Regular and the corner the correction grows with both axes multiplied,
  so at weight 700 with `XOPQ` 53 part of the long arm remains. Display size, narrow and wide heavy styles, the other
  fine-tuning axes (`YOPQ` thins the bars) and thick stems at a light weight are not corrected.

### D37. Round drawings for 25 places where axes are moved together
- **Decision:** `CORRECT` in `round_axis.py` names 25 places instead of the one of D36: the four ends and four corners of `XOPQ`
  and `YOPQ` at weight 1000, at weight 700 with large optical size and at weight 1000 with large optical size, and both thin
  at Regular. The owner asked on 2026-12-29 to fix `r` at a low `YOPQ` and to check the other cases.
- **Why:** each master is rounded well on its own, but the font adds up the changes of all moved axes. The cuts at a stroke end then
  no longer meet, which shows as hooks and notches. Rounding the blended sharp letter directly gives a clean shape at the
  same setting, so the rules are right and only drawings were missing.
- **How the places were chosen:** every pair of ends of ten axes was measured first (141 pairs; those of weight, `XOPQ`,
  `YOPQ` and grade are the worst, heights hardly matter). Then sets were calculated on a grid of 96 settings (four weights, three
  optical sizes, ends and middle of `XOPQ` and `YOPQ`) with 23 letters, 2,208 cases. The rows with 1, 11 and 25 drawings were
  measured on built fonts, the others only calculated. The last column counts cases more than 40 units
  off that also got more than 25 units worse than before.

  | Drawings | Mean distance | Over 40 units off | Got worse |
  |---|---|---|---|
  | 1 (D36) | 34 | 33% | |
  | 11, picked one by one | 25 | 21% | 55 |
  | 15 | 22 | 19% | 19 |
  | 25 (chosen) | 18 | 14% | 5 |
  | 26 to 28 | 16 to 20 | 12% to 16% | 8 to 38 |

- **Letters left out:** adding up the changes can turn a very thin stroke inside out (the tail of `Q`, the slash, with both axes
  thin). Such a letter gets no drawing at that place (`COLLAPSE`), so the font uses the drawings around it.
- **Alternatives:** 11 places, picked by what helped most on average: built and rejected, because `S` at weight 1000 with both axes thin
  got worse. Clean the sharp design too: no (rule 3: the small notch under the arm of sharp `r` is in Roboto Flex).
- **Cost:** the font file grows from 5,422,288 to 6,369,068 bytes (17%), the page's web font with all axes from 2,520,992 to
  2,917,136 (16%), and a full build took 23 minutes. The three other web fonts do not have these axes and stay about the same size.
- **Limits:** a computed drawing is exact only at its own place. A small nick stays on the arm of `y` at weight 1000 with `XOPQ` 175.
  A slight wave stays under the arm of `r` with thin bars, from the notch in the sharp design. Not corrected: `XTRA` with a heavy weight, grade together with a thick `XOPQ`, light weights, and narrow, wide and slanted
  styles with moved fine-tuning axes.

### D31. The page loads a smaller web font and fetches the rest on demand
- **Decision:** the landing page loads an upright web font with optical size 14 to 144 (847,304 bytes). Slanted
  letters are a second file (932,484), loaded when slanted text is shown. A third file with every slant and
  optical size (1,831,360) is loaded by the slant and optical size sliders. The download zip keeps the full font.
  The owner chose this on 2026-12-28 from measured options.
- **Why:** the web font had grown from 1,242,136 to 1,834,840 bytes. The optical size axis is two thirds of it,
  and the page's smallest text is 16 px, so nothing but the slider uses sizes 8 to 14.
- **Alternatives, measured as real woff2 files:** no optical size at all (583,516; display sizes lose their
  design); no slant (1,212,448); width 75 to 125 (1,491,824); fewer extra outline points (`SPLITS` 2: 1,788,948,
  notches return in `~ ζ ς ξ Ą`); a storage tolerance of 1 unit (1,742,836). A split by script was rejected:
  the page shows every script and would download 2,391,700 bytes, and a simple split breaks kerning between
  files (`Р.`, `«Т`) and stress marks (`за́мок`).
- **Not verified:** real Safari and a physical phone. Checked in Chrome, Edge, Firefox and a WebKit build.
- **Where:** the research report is `build/research/woff-size.md` (not in git). The page tooling is in `site/`.
