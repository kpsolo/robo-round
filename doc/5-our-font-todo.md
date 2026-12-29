# 5. To do in our font

State on 29 December 2026, checked in `build/RoboRound-ROND.ttf`. All numbers are [measured].

**Good news:** all 33 Ukrainian letters, ₴, №, « » „ “ and all three apostrophes are there.
German and Turkish are complete too (checked 2026-12-28): `ÄÖÜäöüß ẞ`, `ÇĞİÖŞÜçğıöşü`, `âîû`, `₺`, and with Turkish or
Azerbaijani set as the language `fi` and `ffi` do not join. The kerning of accented pairs was not looked at.

## Fixed

![Before and after](images/ukrainian-fixes.svg)

| Problem | What was done |
|---|---|
| `її` was too tight: 40 units between the letters' dots, 38 inside one ї | The gap between them is now about 112 from Regular to Black. `ЇЇ` got the same treatment |
| Stress marks landed on the next letter | All Ukrainian vowels, plus ы э ё, now have an accent anchor |
| Stressed і kept its dot under the accent | The accent replaces the dot |
| Bold ї had tall, narrow dots: 271 wide and 418 high in Black | They are round, 349 × 360, hang over the sides as in Fixel, and keep a clear gap between them. Same for Ї. Regular is unchanged |
| Heavy `її` needed a wide gap to keep four dots apart | It is now one joined drawing. The two inner dots merge into one wider shape. [Four dots are optional](#three-or-four-dots-in-її) |
| Slanted ends of К, Ж, Х, R looked lumpy when round | Sharp corners are drawn with more curves, so the ends are clean half circles |
| The upper arms of К and Ж were up to 18% thinner than the stems, so their round ends looked small | In the round version they are 94% of the stem, like the legs. The sharp version is unchanged |
| Dots were slightly square | In the round version they are true ovals of the same size, and the merged middle of `її` has round ends |
| In the heaviest styles ї almost touched К, У, Г and brackets | Every neighbour now keeps clear of the dots |
| The font called itself Roboto Flex, which clashed with the real one | It is now Round Sans 0.100. Google is no longer named as the maker; the original copyright and designer credit stay |
| No kerning for other Cyrillic pairs: Latin To −150, Cyrillic То 0 | Cyrillic letters now have the kerning of the Latin letters they resemble: То −150, Та −155, Уд −153, АТ −129, Р. −274 |
| Latin and Greek kerning was broken outside Regular, in the original too: P. was 0 in Black and +274 (pushed apart) in thin condensed | Missing and miscalculated values are filled in: P. is −256 in Black and −215 in thin condensed. Regular and the hand-set display values are unchanged |
| Bars were thin next to round stems in bold display styles: 72% of the stem at weight 600, display size, and the middle bar of B 58% | In the round version, bars of letters and digits are 83% of the stem there, and the middle bar of B is 91% of the outer ones. Regular does not change |
| Round stems looked shorter than round letters, because a round end touches the line in one point | In the round version, stems, legs and the foot of `a` pass the line by 16 to 24 units (`o` passes it by 30). Widths and spacing stay the same |
| `KA` stood far apart in bold display styles: 152 units at weight 600, with `AA` at 63 | The pair is pushed apart by 30 instead of 67 there, so it stands 115 apart. Weight 400 and Regular do not change |
| The apostrophe stood far from its letters in bold styles: `д’` 0 kerning in Black, where Regular spacing would need 76 units less | Lowercase letters and the apostrophe (’ ' ʼ) stand as far apart in every style as in Regular, measured in gaps of "nn": `д’` −38 at weight 700, −76 in Black. Next to ї the apostrophe may come 40% nearer to the dots than another dot |
| The apostrophe looked too heavy in bold round styles | In the round version the apostrophe and curly quotes shrink with weight: full size in Regular, 72% from weight 800 up. The space on both sides stays. The low quotes „ and ‚ shrink the same way, towards the baseline, so „…“ pairs match |
| In heavy round styles `ж`, `к`, `К`, `у`, `я` stood far from their neighbours and from the comma: rounding takes the tip off a leg (K in Black: 197 units on the right) | A heavy round letter gives back 80% of the side room that rounding opened, on each side (`TRIM`). It grows with the stem (`TRIM_FROM`): 46% of that at Regular, full from weight 800. Accented letters follow their letter. A pair that kerning already tucks together keeps 0.3 of the gap in `nn` (`CLOSE`), and a neighbour of ї 20 units, so a side gives back less where such a pair is tight. The sharp design is unchanged |
| The round apostrophe sat too high, more so in bold, where it shrank towards its top | In the round design the apostrophe and the raised quotes shrink towards their lower end and stand 120 units lower in every weight (`QUOTE_DROP`). The owner chose 120 from pictures of 0, 60 and 120 |
| The comma and the full stop stood far from the letter before them in the round design (`к,` 375 units at Regular against 264 sharp) | In the round design `, . ; : …` give back half of their left side room in every weight (`STOP_TRIM`), and letters with legs also move closer at Regular. The owner chose this from pictures of three strengths |
| In heavy round styles the bowl of `я` overhung its leg, which rounding had shortened | In the round design the bowl of `я` and `Я` moves in towards the stem by as much as the leg lost (`BOWL`). Nothing where the leg keeps its length |
| Hook ends in heavy round styles looked like beaks (`л`, `у`, `f`, `j`, `t`, `r`): one corner of the end got a large radius and the other a small one | An end that points sideways is now a round cap: its two corners share the cut half way between the same radius and the same length (`END_SPLIT`), and a cut may follow the hook round a bend of 110° (`END_BEND`) |
| The left tip of `4` had one round and one sharp corner | Corners from 30° are rounded, not 35° (`CORNER`). This adds 6 corners in 5 glyphs: `4`, `Z`, `δ`, `ŋ` and the tabular `4` |
| The arm of round `r` was a short pointed wedge in heavy styles | The arm is 40% longer from weight 800 up (first 80%, then 60% on 2026-12-28; on 2026-12-29 the owner asked for less again in wide and bold styles) (`ARM_OUT`; nothing at Regular) and the letter is as much wider; its end keeps the plain corner rounding (`NO_CAPS`), which gives a level top and a blunt round end. `ŕ`, `ř`, `ŗ` follow |
| Round `y` and `у` had a notch where the arm meets the tail in heavy styles: the drawing has a step of 21 units there and its inner corner is never rounded | In heavy round masters the last curve of the tail is redrawn to run into the arm 0.3 stems up it (`JOIN`, `JOINS`; nothing at Regular) |
| The upper arm of round `k` and `к` stopped short of the leg in heavy styles: its pointed corner is cut off (211 units in Black) | In heavy round masters the end of the arm moves 15% of its length further out (`K_OUT`, `K_OUTS`) and the arm keeps the thickness of the leg (`ARM`). The owner chose this length and asked for the same thickness as the leg |
| Round `x`, `X`, `х`, `Х` were pinched in heavy styles: rounding cuts the pointed corners of the four arms, which took 25% of the width in wide Black (1334 to 1000 units), where `v` loses 13% | In heavy round masters the two strokes lie flatter at the same thickness: their ends move out by 60% of what rounding took off that side (`X_OUT`, `X_OUTS`). Wide Black `x` is now 1139 units, 85% of the sharp width; Black 87%, Bold 86%, display Bold 84%, condensed display Bold 88%. Nothing at Regular, full from weight 800. The owner chose this amount from three pictures on 2026-12-29 |
| Round `x` seemed to lean in Black, most at display size: one stroke is a third thicker than the other (387 and 288 units in Black), and the thinner one is drawn in two halves shifted 76 units against each other. With flat ends that looks right; with round ends the four lobes differ in size and place | In heavy round masters both strokes get the mean thickness and each becomes one straight band (`X_EVEN`). The owner saw three widths for display Black on 2026-12-29 and kept the rule of the text styles there (79% of sharp) |
| In slanted bold round styles the feet of `Д`, `Ц`, `Щ` ran into the next letter (`віддати`) | Side room that rounding opened is measured along the slant, so a rounded top corner no longer counts as room for the foot |
| Between sharp and round (roundness about 20 to 80) heavy stroke ends had a notch and a small knob: `a`, `s`, `c`, `e` and others. A cut that runs round a curved side met the cap at an angle in the shapes between | Up to 3 curves on each side of a rounded corner get one more point (`SPLITS`). Each curve under the cut becomes the part of the round end that turns the same way, so sharp and round have the same direction at every point. Full roundness and the sharp design look as before. Steps that reshape a letter afterwards (bowl of я, arm of r) move such a curve as one (`move_points`). The font file grew from 4.47 to 5.37 MB |
| Between sharp and round the foot of `a` had a bump on the right in heavy styles: the flare of the sharp foot stood at half its size beside a half round corner | A side that bends away from its corner under the cut (`AWAY`, more than 5 degrees) is spread over the first 40% of the round end, piece by piece by length. In between, the bend out and the bend in cancel and the side runs straight into the corner. Full roundness is unchanged |
| The left side of the bowl of round `я`, `Я` was wavy in heavy styles, and in slanted ones a corner of the leg showed where the bowl meets it | The bowl still moves in as far as rounding shortens the leg (`BOWL`), but the change now grows smoothly from the foot of the letter to the counter, not over the bar alone. The top of the leg moves with the bowl, so the leg stands a little steeper |
| The counter of `д` (and `Д`, `я`, `A`, `R`) stayed a sharp box in heavy round styles | A counter smaller than 1.2 stems gets round corners, fully below 0.6 stems (`HOLE`). Regular is unchanged |
| In `кую` the gap after у looked smaller than the gap before it | `ую` is pushed apart by 0.045 of the gap in "nn": 13 units in Regular, 12 at weight 700 |
| In light narrow styles at small optical sizes the stem of `ї` was a crooked wedge (weight 324, width 25, optical size 8), also in the joined `її`. The same fault twisted one arm of `Ж`, a bar of `₽`, the dot of `!` on the `XOPQ` axis and five stacked capital accents. All of it is in the original Roboto Flex | In a few masters those contours started at another corner than in Regular, so the styles in between were twisted. `tools/fix_start_points.py` gives them the start point of Regular: 21 contours. Four of them sit in grade masters whose values were off as well, and those are corrected |
| With a heavy weight and thinned stems (the fine-tuning axis `XOPQ` low, as the page's tester allows) round letters kept their heavy-weight changes: the arm of `r` stayed long and became a thin crooked flag (weight 700, width 69, `XOPQ` 53: round `r` 45 units wider than sharp) | The round design gets one more drawing, for weight 1000 with `XOPQ` 27. Nobody drew that master: it is computed from the two masters and Regular, then rounded by its real stem thickness (`CORRECT`, `mix` in `round_axis.py`). The next row extends this |
| With several fine-tuning axes moved at once the round letters broke, worst with thin bars (`YOPQ` 25): a hook under the arm of `r`, notches in `S`, `s`, `e` and the comma, one arm of `K` and `Ж` far too thick (weight 700, grade -200, `XOPQ` 27, `YOPQ` 25). The sharp design is clean there, apart from a small notch under the arm of `r` that Roboto Flex has too | The round design has 25 computed drawings for such places instead of one (`CORRECT`, `mix`, `recipe`): every end of `XOPQ` and `YOPQ` at weight 1000 and at weight 700. Measured on the built font at 96 settings, the share of letters more than 40 units from the shape rounded directly fell from 33% to 14%; at the settings of the report the mean distance fell from 39 to 12 units. Left: a slight wave under the arm of `r`, from the notch in the sharp design, and a small nick on the arm of `y` at weight 1000 with `XOPQ` 175 |

![Kerning and bold dots before and after](images/kerning-and-dots.svg)

`ії` and `їй` needed no change at Regular: their dots were already far enough apart.

**Known limit:** at the far end of the fine-tuning axis `XOPQ` (175, very thick stems) four-dot `її` is still tight.
That master has no kerning of its own.

## Three or four dots in її

![Joined and four-dot її](images/yi-yi.svg)

| Form | How to get it |
|---|---|
| Joined, inner dots merged | Default. It is a standard ligature (`liga`) |
| Four dots | Turn on stylistic set 1. In CSS: `font-feature-settings: "ss01"`. In design apps: Stylistic Sets |

- The merged middle is 1.6 times as wide as a dot, a little less where space is short. In Fixel it is a normal dot.
- `ЇЇ`, `Її` and `ії` always keep all their dots.
- Under a stress mark (`її́`) the letters stay separate, so the mark sits over the right one.
- Turning ligatures off also gives four dots. Browsers do that by themselves when text has letter spacing.

## How the Latin kerning was repaired

- Most masters lacked about 485 of Regular's 710 pairs. The compiler reads a missing pair as 0.
- Some corner masters had been calculated from masters with such gaps, so many pairs were exactly minus Regular.
- About 70 missing pairs per master came from the master's own plain letters. The rest are estimates: Regular, scaled to
  that master, then weakened where the drawings showed that letters would come too close.
- The estimates passed the spacing check, but nobody has judged them by eye in every style.

**Known limits of the round version:**
- Thicker bars stop where the counters get small: 82% of the stem at weight 700 display, 77% at weight 800,
  71% in Black display (a counter may lose 15% of its height, and up to 10% more for the middle bar).
- A stem under an accent that is a separate part (ï, Í, ĺ) comes up to 24 units closer to the accent,
  because the tool sees one drawing at a time. Dots drawn with their letter (i, j, ї, !) keep 90% of their gap.
- The small apostrophe in Black display is close in size to the dots of ї, so `’ї` can read as three dots.
  The owner chose this size from pictures.
- Heavy round letters with diagonal ends are narrower than their sharp form, so text can reflow when roundness
  changes. The owner chose 80% from pictures on 2026-12-27; at 80% `жж` almost touch in Black display.
- How much a letter gives back differs between masters, because one tight kerned pair holds a whole side: in Black
  display `K` gives back less on the right than in Black text. `K,` in Black display is still wider than `H,`.
- Condensed display masters give back least: there every pair counts as kerned as tightly as in the tightest
  display master (`TIGHT_IN`), because kerning between masters is tighter than at them.
- A glyph made of two letters (a ligature drawn from parts) keeps its width, while its letters move.
- A counter that is one self-crossing outline (`4`, `e`) is not rounded.
- In Black, pairs such as `ЩА`, `ЦА`, `АД`, `KA`, `AA`, `ЖЖ` touch in the round design, most in slanted styles. They touch
  the same way in the sharp design (the base font's Black spacing); the closer round spacing gave back the room
  rounding had opened. The guard covers only pairs with explicit kerning. The owner saw a picture on 2026-12-27
  and chose to publish as is. A fix would be a minimum gap for every pair in round, or kerning in heavy masters.
- In display Black the round `x` stands about 134 units from a stem (`nx`, `xi`), where `nn` is 85 and the sharp `nx` is 30. `ox` is kerned by -110 units
  there, for the pointed corners of the sharp `x`; with round ends that pair is already at its limit (26 units), so `x` cannot give back
  side room on that side. Kerning is the same for sharp and round. `ROUND_SHOW="x"` lists the pairs that hold a letter.
- In condensed display Black the round `ox` and `xo` are 5 and 4 units apart (19 before the wider `x`; the sharp pair 10, round `oo` 8,
  `nn` 14). Every pair is that tight in this style. In condensed display Bold `ox` is 23 units (`nn` 46, before 51).
- The Cyrillic check measures a fixed list of pairs. `дд` and `Цд` are not on it, so it did not see the slanted feet collide.
- With the longer arm of `r`, a comma or full stop after it stands further from the stem than before.
- The bowl rule covers `я` and `Я` only. Latin `R`, their mirror image, is unchanged; nobody has asked for it.
- `ку` is not pulled together, although it looks loose in bold round styles (198 units at weight 700, `нн` 260).
  With sharp corners the tips are 9 to 30 units apart, and kerning is the same for both.
- Ends that point sideways are round caps but are not lengthened: the hook of `t`, the foot of `Л`, arms and
  crossbars. A small notch stays where a short hook meets its stem.
- The owner marked the crossbar of `t` (2026-12-27) and then skipped the question of what to change there.
  Lengthening the foot of `Л` put it 2 units from `Е` at weight 600, display size.

**Known limits of the kerning:** `Ty` and `Ту` almost touch in wide Black with sharp corners, without any kerning. `F.` is not kerned in the
widest Black at display size; the original has 0 there.

## Still to do

| # | Problem | Why it matters | How to fix |
|---|---|---|---|
| 1 | **Bulgarian and Serbian forms are switched off** | Those readers get default shapes | See below |
| 2 | Missing Ѐ ѐ | Macedonian | Е with a grave accent |
| 3 | Missing Ӣ ӣ | Tajik. The only gap in Google's Cyrillic Core set | И with a macron |
| 4 | No Bashkir or Chuvash alternates | Smaller audience | Draw Ғ Ҙ Ҫ variants |
| 5 | Д and Л after capitals (ГД, ТЛ, УД) are not kerned | No Latin letter has their shape, so there was nothing to copy | Kern by eye |
| 6 | Д and Л almost touch the capital before them at display size: `ЕЛ` 12 units and `ЕД` 13 at weight 600, where `нн` is 186 | Ukrainian headlines | Push these pairs apart. `check_uniformity.py --style "wght=600,opsz=144"` lists them |
| 7 | Cyrillic letters are kerned differently from the Latin letters of the same shape at display size: `ET` +87, `ЕТ` 0. The check finds 130 such groups | English and Ukrainian headlines are spaced differently | Let `cyrillic_kerning.py` take the display values too, then run `check_uniformity.py` |
| 8 | 693 pairs almost touch in 22 styles, most of them thin or condensed at display size (`AA` 0 units in thin condensed). The original has the same | Thin headlines | Decide per style whether to push them apart; the check lists them, worst style first |
| 9 | Round `ҳ`, `Ҳ`, `ӿ`, `Ӿ` keep the pinched shape that `х` had in heavy styles: they are drawn apart, with a descender or a bar | Tajik, Uzbek and Nivkh headlines | Lay their strokes flatter as in `x_out`, and move the descender with the foot |
| 10 | No check looks at the shapes between sharp and round. `check_round.py` passes with `SPLITS` 0, when heavy stroke ends have a notch and a knob at roundness 20 to 80 | A change to the rounding can bring the notches back unseen | A check that measures the turn of the outline at heavy stroke ends at roundness 30, 55 and 80. Until then: pictures |
| 11 | A small kink at the end of the arm of round `r` near roundness 55, heavy styles. It was there before the extra points | Bold headlines at half roundness | Treat the arm end like the stroke ends of D30 |
| 12 | The foot corner of `a` looks a little tighter than that of `n` at roundness 56, heavy styles | The same | Compare the two cuts in `round_contour` |
| 13 | Round `v`, `y`, `k`, `V`, `A`, `K` are 11 to 16% narrower than sharp in Black, for the same reason as `x` was (25%). Nobody has asked for a change | Text reflows when roundness changes | The strokes could lie flatter, as in `x_out` (D32) |
| 14 | A full build takes 7 to 23 minutes (ten builds on 2026-12-28 and 29: 399 to 1394 s). Most letters do not change between builds | Every fix waits for it | Keep the round drawing of a glyph whose source and settings did not change. Profile first (lesson in [doc/8](8-fix-log.md)) |

## Bulgarian and Serbian are nearly free

The drawings already exist in the Roboto Flex source. The rules that use them are commented out in
`robo-round/sources/1A-drawings/features/RobotoFlex.fea`, in the `locl` feature. The source does not say why.

![Unused Bulgarian and Serbian drawings](images/our-hidden-forms.svg)

Before switching them on:
1. Check the drawings across all weights and widths. They may be unfinished.
2. The list in the file has no rules for ч and н, although both have Bulgarian drawings.
3. There is no Bulgarian Ф. That one is optional.
4. Of the Serbian drawings, only upright б looks different, so only б needs a rule.
5. Have a Bulgarian and a Serbian reader look at the result.
