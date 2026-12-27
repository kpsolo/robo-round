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
| Bold ї had tall, narrow dots: 271 wide and 418 high in Black | They are round, 349 × 360, and hang over the sides as in Fixel. Same for Ї. Regular is unchanged |
| Heavy `її` needed a wide gap to keep four dots apart | It is now one joined drawing. The two inner dots merge into one wider shape. [Four dots are optional](#three-or-four-dots-in-її) |
| In the heaviest styles ї almost touched К, У, Г and brackets | Every neighbour now keeps clear of the dots |
| The font called itself Roboto Flex, which clashed with the real one | It is now Round Sans 0.100. Google is no longer named as the maker; the original copyright and designer credit stay |
| No kerning for other Cyrillic pairs: Latin To −150, Cyrillic То 0 | Cyrillic letters now have the kerning of the Latin letters they resemble: То −150, Та −155, Уд −153, АТ −129, Р. −274 |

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

## Still to do

| # | Problem | Why it matters | How to fix |
|---|---|---|---|
| 1 | **Latin kerning is broken outside Regular** | This comes from the original Roboto Flex. P. is 0 in Black, and +274 (pushed apart) in thin condensed. Cyrillic does not have this problem | Fill the gaps the same way `tools/cyrillic_kerning.py` does for Cyrillic |
| 2 | **Bulgarian and Serbian forms are switched off** | Those readers get default shapes | See below |
| 3 | Missing Ѐ ѐ | Macedonian | Е with a grave accent |
| 4 | Missing Ӣ ӣ | Tajik. The only gap in Google's Cyrillic Core set | И with a macron |
| 5 | No Bashkir or Chuvash alternates | Smaller audience | Draw Ғ Ҙ Ҫ variants |
| 6 | Д and Л after capitals (ГД, ТЛ, УД) are not kerned | No Latin letter has their shape, so there was nothing to copy | Kern by eye |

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
