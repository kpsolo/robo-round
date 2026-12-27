# 1. Ukrainian

## The alphabet

33 letters ([Ishida](https://r12a.github.io/scripts/cyrl/uk)):

`А Б В Г Ґ Д Е Є Ж З И І Ї Й К Л М Н О П Р С Т У Ф Х Ц Ч Ш Щ Ь Ю Я`

![Letters specific to Ukrainian](images/ukrainian-letters.svg)

Compared with Russian, Ukrainian adds **Ґ Є І Ї** and does not use **Ё Ъ Ы Э**. "Supports
Cyrillic" therefore does not mean "supports Ukrainian": one
[developer's check](https://dou.ua/goto/Mslp) of web packages of Google Fonts found seven families labelled Cyrillic without Є І Ї Ґ.

## The four letters to get right

### Ґ ґ (U+0490, U+0491)
- It is Г with an [upturn at the end of the bar](https://en.wikipedia.org/wiki/Ghe_with_upturn).
- It is a different sound from Г and changes meaning, so the upturn must be visible at text sizes. [practice]
- Give the upturn about the weight of the bar. If it is too short it reads as Г, too tall it looks like a separate mark. [practice]
- It is a letter in its own right: check that line spacing does not clip the capital's upturn. [practice]
- It is not Г plus an apostrophe. A [TypeDrawers thread](https://typedrawers.com/discussion/comment/56978) corrects exactly that mistake.

### Є є (U+0404, U+0454)
- It comes from the ["broad E"](https://en.wikipedia.org/wiki/Ukrainian_Ye) of old manuscripts. Э faces the other way.
- Draw it with С and Е in view: same roundness as С, bar at a height that suits Е and З. [practice]
- Do not just mirror Э. The open side changes how the curve ends and how it spaces. [practice]
- Keep it clearly different from the euro sign €. [practice]

### І і (U+0406, U+0456)
- Same shape as Latin I i, but a **different character**. Both must be in the font, and
  Ukrainian text must never use the Latin letter: search, sorting and spelling break.
- It is very narrow and very common, so its spacing sets the rhythm of Ukrainian text. [practice]

### Ї ї (U+0407, U+0457)
- The hardest one, because two dots sit on the narrowest letter.
- **`її` is a real word ("her")**, and `ії` is a common word ending (Марії, історії).
- John Hudson [recommends](https://typedrawers.com/discussion/comment/56978) kerning for `ії`, `їі` and `її`
  in any case, and optionally narrower dots, by default or only in context. [opinion]
- **Bold ї needs its own dots.** They must be smaller than the dot of і, stay round, and hang over the sides of the stem.
  In Fixel Black the dots are 165 × 170 per 1000, the dot of і is 219 × 188, and each side hangs over by 26. [measured]
- [Fixel](https://github.com/MacPaw/Fixel) (MacPaw, free licence) replaces `її` with one drawing that has **three** dots, the middle one shared.
  Commissioner swaps in two special ї, also with three dots. Both leave `ЇЇ` and `ії` alone. [measured]
  Our font joins them too, but merges the inner dots into one wider shape, with [four dots as an option](5-our-font-todo.md#three-or-four-dots-in-її).
- [Ambulatoria](https://minttype.com/superfamilies/ambulatoria) (Mint Type, a paid font made in Ukraine) also has smaller, overhanging dots in its semibold italic.
  Only its specimen pictures were checked.
- The Inter font [solved it](https://github.com/rsms/inter/issues/479) with a narrower ї used only when two stand together,
  plus kerning as a fallback.

## Punctuation

| Item | Use | Source |
|---|---|---|
| Quotes | «…» outside, „…“ inside | [Unicode CLDR](https://github.com/unicode-org/cldr-json/blob/main/cldr-json/cldr-misc-full/main/uk/delimiters.json) |
| Apostrophe | ʼ (U+02BC) is the letter form, ’ (U+2019) is common in typeset text, ' is what people type. Support all three, drawn to match | [Ishida](https://r12a.github.io/scripts/cyrl/uk), [CLDR](https://github.com/unicode-org/cldr-json/blob/main/cldr-json/cldr-misc-full/main/uk/characters.json) |
| Domain names | Only ʼ (U+02BC) is allowed | [ICANN](https://www.icann.org/sites/default/files/packages/lgr/lgr-second-level-ukrainian-language-13aug26-en.html) |
| Stress mark | Combining acute U+0301, in dictionaries and schoolbooks: за́мок (castle), замо́к (lock) | [Ishida](https://r12a.github.io/scripts/cyrl/uk) |
| Hryvnia ₴ | U+20B4. Cursive г with two horizontal strokes. May stand before or after the amount | [Wikipedia](https://en.wikipedia.org/wiki/Hryvnia_sign) |
| Number sign | № (U+2116) | [CLDR](https://github.com/unicode-org/cldr-json/blob/main/cldr-json/cldr-misc-full/main/uk/characters.json) |

The apostrophe is mandatory spelling (обʼєкт, імʼя), not decoration. Kern it: it often sits
between a letter and є, ї, ю or я. [practice]

Stress marks need anchors on every vowel: а е є и і ї о у ю я. On і the dot should normally give way
to the accent; Google's [diacritics guide](https://googlefonts.github.io/gf-guide/diacritics.html) describes the substitution.

## A short history

| When | What happened |
|---|---|
| 1619 | Meletius Smotrytsky's grammar [introduces ґ](https://en.wikipedia.org/wiki/Ghe_with_upturn) |
| 1708 | Peter I's [Civil Script](https://en.wikipedia.org/wiki/Ukrainian_alphabet) brings Latin-influenced letterforms to non-religious printing |
| 1886 | The [Zhelekhivka](https://en.wikipedia.org/wiki/Ukrainian_alphabet) spelling standardises ї and ґ |
| 1917-1919 | Heorhii Narbut draws his [Ukrainian ABC](https://uk.wikipedia.org/wiki/Нарбут_Георгій_Іванович), drawing on Ukrainian Baroque and old printed books |
| 1933 | Ґ is [removed](https://en.wikipedia.org/wiki/Ghe_with_upturn) from Soviet Ukrainian spelling. The diaspora keeps it |
| 1990 | Ґ [returns](https://en.wikipedia.org/wiki/Ghe_with_upturn), and Ь moves from the end of the alphabet to before Ю |
| 2019 | The [current spelling rules](https://en.wikipedia.org/wiki/Ukrainian_alphabet) are approved |
| 2026 | The culture ministry presents [Zakon](https://euromaidanpress.com/2026/10/29/meet-zakon-ukraine-creates-its-own-national-font-amid-de-russification-push/), a state typeface based on the work of six Ukrainian artists, Narbut among them |

So Ґ carries history: it was removed by decree and came back. Leaving it out is more than a small technical gap.

## Is there a "Ukrainian style" of letters?

There is no separate standard set of Ukrainian shapes for the shared letters. Google's
[Cyrillic glyph sets](https://github.com/googlefonts/glyphsets) list Bulgarian, Serbian, Macedonian, Bashkir and Chuvash
alternates, but none for Ukrainian. [measured] What exists is a tradition you can choose to draw on:

- **Skoropys**, the fast handwriting of the Cossack era. In the 17th century the Ukrainian kind
  [joined letters more](https://uk.wikipedia.org/wiki/Скоропис) than the Belarusian and Russian kinds, and drew б, в, ж, ї and я its own way.
- **Narbut's lettering**, which mixed old manuscripts and prints with European roman type.
- **Vasyl Chebanyk's [Ruthenia](https://uk.wikipedia.org/wiki/Рутенія_(шрифт))**, which proposes new shapes for many letters. These are his proposals, not a standard. [opinion]

For a neutral interface font like ours, use standard shapes by default. A historical flavour could
become an optional stylistic set (`ss01`).

## Test strings

```
Її їжак з’їв ґаву. Марії, Індії, історії, їхні, поїзд, під’їзд
Ґанок ґудзик ґрунт аґрус ГҐ гґ
Єдність, моє, єєєє, ЄСЕЗ
за́мок замо́к  є́ ї́ і́ ю́ я́
«Зовнішні „внутрішні“ лапки» № 5, 1 250 ₴, ₴1 250
пʼять п’ять п'ять обʼєкт
Жебракують філософи при ґанку церкви в Гадячі, ще й шатро їхнє п’яне знаємо.
```

The last line is a pangram: it uses all 33 letters.
