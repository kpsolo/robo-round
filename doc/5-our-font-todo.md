# 5. To do in our font

State on 27 December 2026, checked in `build/RoundSans-ROND.ttf`. All numbers are [measured].

**Good news:** all 33 Ukrainian letters, ₴, №, « » „ “ and all three apostrophes are there.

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
| The apostrophe looked too heavy in bold round styles | In the round version the apostrophe and curly quotes shrink with weight: full size in Regular, 72% from weight 800 up. The space on both sides stays |
| In `кую` the gap after у looked smaller than the gap before it | `ую` is pushed apart by 0.045 of the gap in "nn": 13 units in Regular, 12 at weight 700 |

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
- `ку` is not pulled together, although it looks loose in bold round styles (198 units at weight 700, `нн` 260).
  With sharp corners the tips are 9 to 30 units apart, and kerning is the same for both.
- Ends that point sideways are not lengthened: the hook of `t`, the foot of `Л`, arms and crossbars.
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

## Bulgarian and Serbian are nearly free

The drawings already exist in the Roboto Flex source. The rules that use them are commented out in
`round-sans/sources/1A-drawings/features/RobotoFlex.fea`, in the `locl` feature. The source does not say why.

![Unused Bulgarian and Serbian drawings](images/our-hidden-forms.svg)

Before switching them on:
1. Check the drawings across all weights and widths. They may be unfinished.
2. The list in the file has no rules for ч and н, although both have Bulgarian drawings.
3. There is no Bulgarian Ф. That one is optional.
4. Of the Serbian drawings, only upright б looks different, so only б needs a rule.
5. Have a Bulgarian and a Serbian reader look at the result.
