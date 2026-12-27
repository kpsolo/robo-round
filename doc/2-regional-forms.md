# 2. Same letters, different countries

Unicode gives Cyrillic к one code, whether the text is Ukrainian or Bulgarian. The *shape* can
still differ by country. A font handles this with the OpenType feature
[`locl`](https://learn.microsoft.com/en-us/typography/opentype/spec/features_ko), which swaps shapes when the text is tagged with a language.

The usual default descends from Russian printing. It became
[the default through history](https://www.myfonts.com/a/font/content/cyrillic-script-variations-and-the-importance-of-localisation).

## Overview

| Language | OpenType tag | HTML `lang` | What changes |
|---|---|---|---|
| Ukrainian | `UKR` | `uk` | Extra letters Ґ Є І Ї. Shared letters use the default shapes |
| Russian | `RUS` | `ru` | Default shapes. Has Ё Ъ Ы Э |
| Belarusian | `BEL` | `be` | Extra letter Ў. Uses І, not И. Has an apostrophe |
| Bulgarian | `BGR` | `bg` | Most lowercase letters, plus Д Л and often Ф |
| Serbian | `SRB` | `sr` | б in upright, б г д п т in italic. Extra letters Ђ Ј Љ Њ Ћ Џ |
| Macedonian | `MKD` | `mk` | Close to Serbian, plus ѓ. Extra letters Ѓ Ѕ Ј Ќ Љ Њ Џ |
| Bashkir | `BSH` | `ba` | Ғ Ҙ Ҫ |
| Chuvash | `CHU` | `cv` | Ҫ |

Tags are from Microsoft's [registry](https://learn.microsoft.com/en-us/typography/opentype/spec/languagetags). Careful: `CHU` is Chuvash. Church Slavonic is `CSL`.

## Bulgarian

![Bulgarian and default forms](images/bulgarian.svg)

Bulgarian lowercase follows handwriting, so it has more ascenders and descenders and
[differs more from the capitals](https://www.myfonts.com/a/font/content/cyrillic-script-variations-and-the-importance-of-localisation).

| Letter | Bulgarian form |
|---|---|
| **к** | Like Latin k, with a tall stem |
| **в** | Tall, with a handwritten loop |
| **ж, ю** | The vertical stem rises to ascender height |
| **д** | Like Latin g, drops below the baseline |
| **з** | Handwritten, drops below the baseline |
| **г** | Like a mirrored Latin s |
| **и, й** | Like Latin u |
| **п** | Like Latin n |
| **т** | Like Latin m |
| **л, Л** | A triangle, like Greek Λ |
| **Д** | Triangular |
| **ц, ш, щ** | Rounded, like и |
| **ъ, ь** | Handwritten, and need larger bowls |

Shapes are from [type.today](https://type.today/en/journal/bulgarian). That в ж к ю rise and д з descend was checked in Commissioner,
Geologica, TikTok Sans and the unused drawings in our own source. All four agree. [measured]

**Why it exists.** Printing reached Bulgaria later than Russia, so letters
[stayed closer to handwriting](https://www.myfonts.com/a/font/content/cyrillic-script-variations-and-the-importance-of-localisation). From the late 1950s Bulgarian designers, with Vasil Yonchev in a main role,
[turned this into a system](https://bg.wikipedia.org/wiki/Българска_кирилица) that separates lowercase from capitals.

**Status.** Bulgarian Wikipedia [reports](https://bg.wikipedia.org/wiki/Българска_кирилица) that the Institute for Bulgarian Language made these forms the norm
in its official online dictionary in May 2024. Not every designer agrees with splitting Cyrillic in two: Botio Nikoltchev
[argues](https://localfonts.eu/?p=141) for one Cyrillic that offers both. [opinion]

**Drawing tips** from [type.today](https://type.today/en/journal/bulgarian):
- г tends to lean right and needs correcting.
- Triangular л leaves a light spot in text and needs kerning.
- Bulgarian forms take more room than the default ones.

## Serbian

![Serbian italic and upright forms](images/serbian.svg)

**Italic** is where it matters most. Five letters differ: [б г д п т](https://en.wikipedia.org/wiki/Serbian_Cyrillic_alphabet).

| Letter | Default italic | Serbian italic |
|---|---|---|
| г | like a mirrored s | like ı with a bar above |
| д | like ∂ | like Latin g |
| п | like Latin n | like u with a bar above |
| т | like Latin m | like an upside-down m with a bar above |
| б | tail bends to the right | its own form, close to Greek δ |

**Upright**: sources disagree. Wikipedia says upright forms are the same everywhere, while
[LocalFonts](https://localfonts.eu/typography-basics/fonts-the-importance-of-localisation/local-features/serbian-cyrillic-feature-locl/) replaces б. In practice fonts do change it: Commissioner, Geologica and TikTok Sans all
have a Serbian upright б, and so does Google's core glyph set. [measured] Include it.

A Russian italic т looks like м to a Serbian reader, so this is about legibility, not only taste. [practice]

## Macedonian

- The italic follows Serbian for д, п and т. [LocalFonts](https://localfonts.eu/typography-basics/fonts-the-importance-of-localisation/local-features/macedonian-cyrillic-feature-locl/) gives г its own Macedonian form.
- **Not settled:** whether italic ѓ keeps the bar as well as its accent. Designers
  [disagree](https://typedrawers.com/discussion/comment/28464), so ask a Macedonian reader.
- The font also needs Ѐ ѐ and Ѝ ѝ, used to tell similar words apart.

## Bashkir and Chuvash

![Bashkir and Chuvash forms](images/bashkir-chuvash.svg)

- **Ҫ ҫ and Ҙ ҙ:** many fonts give them a plain straight descender. Bashkir alternates use a curved tail,
  and Chuvash Ҫ is often drawn [like a cedilla](https://typedrawers.com/discussion/comment/69091). [opinion]
- **Ғ ғ:** in the Bashkir form the stroke sits to the right of the stem instead of crossing it. [measured in Commissioner]

## Belarusian

- **Ў ў** is У with a breve. Use the Cyrillic breve, the same one as on Й. [practice]
- The apostrophe is used in spelling but [not counted as a letter](https://en.wikipedia.org/wiki/Belarusian_alphabet).

## Montenegrin

Adds [С́ с́ and З́ з́](https://en.wikipedia.org/wiki/Montenegrin_alphabet). They appear to have no single code, so they are typed as a letter plus combining
acute. They only look right if the font has mark anchors.

## Kazakh, Tatar, Kyrgyz and others

Many letters are a base letter plus a descender or bar: Қ Ң Ҳ Ү Ұ. Draw the descender the same way as on Ц and Щ
unless a language asks for something else. [practice]

## Quotation marks

| Language | Outer | Inner |
|---|---|---|
| Ukrainian, Russian, Belarusian | «…» | „…“ |
| Bulgarian | „…“ | „…“ |
| Serbian | „…” | ’…’ |
| Macedonian | „…“ | ‚…‘ |

From [Unicode CLDR](https://github.com/unicode-org/cldr-json/tree/main/cldr-json/cldr-misc-full/main). Note that Serbian closes with ” and Ukrainian with “.

## Adding regional forms to a font

```
languagesystem cyrl dflt;
languagesystem cyrl BGR;
languagesystem cyrl SRB;

feature locl {
  script cyrl;
  language BGR; sub ka by ka.bgr;
  language SRB; sub be by be.locl;
} locl;
```

- Add the same shapes as a stylistic set too. Many apps
  [do not pass the language on](https://localfonts.eu/typography-basics/fonts-the-importance-of-localisation/local-features/serbian-cyrillic-feature-locl/).
- Test in a browser with `<span lang="bg">` and `<span lang="sr">`.
- Never make a regional form the default for everyone.
