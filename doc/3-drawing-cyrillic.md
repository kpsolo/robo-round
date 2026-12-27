# 3. Drawing Cyrillic

## Three things that surprise Latin designers

1. **Lowercase looks like small capitals.** Most upright letters keep the capital's shape:
   в, г, д, ж, и, к, л, м, н, п, т. There are [few ascenders and descenders](https://r12a.github.io/scripts/cyrl/uk), so text forms an even band
   and spacing matters more.
2. **Italic is a different drawing.** и, п, т, г and д change shape completely.

   ![Upright and italic compared](images/upright-italic.svg)

   Slanting the upright gives an *oblique*, not an italic. Our font has a slant axis, so it is an oblique.
3. **Similar is not identical.** Many Cyrillic letters look like flipped Latin ones but are drawn separately.

   ![Cyrillic beside Latin](images/cyrillic-latin.svg)

Maria Doreuli [says](https://localfonts.eu/journal/maria-doreuli-cyrillic-fonts-are-on-the-rise/) most problems come from applying one script's rules to another, and advises looking at
letters instead of measuring them. [opinion]

## A good order to draw in [practice]

1. **Н О П н о п**: sets stems, rounds and spacing.
2. **Copied from Latin as is:** А В Е К М О Р С Т Х, then check К separately.
3. **Built from those:** Г Ґ Ц Ш Щ И Й Ч Ь Ю Я Є З.
4. **The hard ones:** Д Л Ж Ф Б У.
5. **Marks:** Й Ї Ё Ў, then stress accents.

## Letter by letter

Points marked with a link are sourced. The rest is [practice].

| Letter | What to watch |
|---|---|
| **Б б** | б is not the number 6. Its tail needs a clear bend and direction, and should agree with the legs of к ([Bagdasaryan](https://localfonts.eu/typography-basics/type-design/best-practices/a-look-at-the-cyrillic-letter-%d0%b1/)). Б has a flat top and is not B |
| **Г Ґ** | Open on the right, so it leaves a hole. Usually narrower than П |
| **Д д** | The feet must not be too long or heavy. Left side slanted or curved, matching Л |
| **Ж ж** | Three strokes meet in the middle, so it [tends to look heavy](https://design.google/library/scripting-cyrillic). Thin the joins, as was done in Amatic SC. Wide, but not twice К |
| **З з** | Not the number 3. Usually narrower and more upright in the waist |
| **И Й** | Not a mirrored N. In serif fonts the diagonal is thin and the stems thick, unlike N |
| **К к** | Often drawn with its own arms, which should agree with Ж. к has no ascender in the default form |
| **Л л** | Same left side as Д. Too pointed and it looks Bulgarian |
| **У у** | У is not Y: its diagonal runs down to the baseline. у usually equals Latin y |
| **Ф ф** | Very wide. The stem [often rises above cap height](https://localfonts.eu/typography-basics/type-design/best-practices/maxim-zhukov-cyrillic-%d1%84-and-greek-%cf%86/). Greek Φ is a separate drawing |
| **Ц Щ** | Descenders short and light, identical on both. ш is wider than н |
| **Ч ч** | The bowl joins above the middle. Not the number 4 |
| **Ь Ы Ъ** | The bowl is like Б and В, but adjust each. Ь is not a small b |
| **Э Є** | They face opposite ways. Balance each on its own |
| **Ю ю** | The round part is narrower than О, or the letter gets too wide |
| **Я я** | Not a mirrored R. The leg and bowl need their own balance |

### The breve on Й and Ў
The Cyrillic breve is [drawn differently](https://r12a.github.io/scripts/cyrl/uk) from the Latin one. It is typically heavier at both ends and lighter in the
middle, while the Latin breve is the opposite. [practice] In a low-contrast font like ours the difference is small.

## Rounded letters (our `ROND` axis) [practice]

- Rounding shortens strokes to the eye. Let round ends reach slightly past the baseline and x-height.
- Short parts suffer first: the feet of Д Ц Щ, the upturn of Ґ, the bar of Є. Check them at small sizes.
- Rounded dots on ї look bigger, so they collide sooner.
- Inner corners stay sharp to keep joins in Ж and К clean.

## Spacing

- Set `н` and `о` first, then test every letter between them: `ннанн ооаоо`. [practice]
- [ParaType](https://info.paratype.ru/?p=6874) advises not giving every letter the same side spaces. [opinion]
- т does not need tighter sides. Ours are 29 per 1000 of letter height; Commissioner, Nunito Sans, Geologica and TikTok Sans have 10-49.
  Its gaps are handled by a little kerning, and mostly by none in ст, ти, ть. [measured]
- In a rounded font the thin upper arms of К and Ж show up as small round ends. Make them nearly as thick as the legs. [practice]
- Do not copy the kerning of Latin AY to АУ. У has a tail at the bottom left that runs into А. [measured]
- г followed by д leaves a white hole unless kerned (same source).
- In кл and дл the hole is at the top, and kerning does not fix it. Adjust the shapes instead (same source).

Open pairs to look at [practice]. For the order of importance, see [what to kern first](6-letter-frequency.md#what-to-kern-first-in-our-font):

```
її ії їі їх      (dots)
Га Го Ге Гл Ґа Ґу га го гд ґа ґу
Та То Те Тя та то тя
Ут Уд Ую Уя ую уя
Ра Рд Ль ль дь ть
п’я об’є з’ї п’ю
«А» „А“ «Т» „Л“
```

LocalFonts has a large collection of [Cyrillic kerning strings](https://localfonts.eu/typography-basics/working-with-texts/cyrillic-kerning-pairs/), including Ukrainian apostrophe pairs.
