# 6. How often Ukrainian letters and pairs occur

**In short:** 13 letters make up about 72% of Ukrainian text, and 256 letter pairs make up 90% of all pairs.
Get those right first. Ї, є and the apostrophe are rarer but appear on every page, so readers will notice them.
Ґ is very rare, about once in 1,100 words, but it must still be there.

## Where the numbers come from

| Source | Text | Size | Gives |
|---|---|---|---|
| **Our count** | [BrUK corpus](https://github.com/brown-uk/corpus), checked modern texts in nine genres, 2010-2018 | 805 texts, 513,005 words, 3.0 million letters | Letters, pairs, capitals, punctuation, apostrophe |
| [FineFreq](https://huggingface.co/datasets/lgi2p/finefreq) | Web pages, 2013-2024 | 121 billion letters | Letters, capitals |
| [Simia](http://simia.net/letters/) | Ukrainian Wikipedia, 2012 | 323 million characters | Letters, top 50 pairs |
| [Sushko and others, 2010](https://jrnl.kai.edu.ua/index.php/ZI/article/view/1968/1959) | Websites in five styles | 900,123 words | Letters, all pairs |
| [Grzybek and Kelih, 2005](https://homepage.univie.ac.at/emmerich.kelih/wp-content/uploads/p2005_pg_ke_gra_ua1.pdf) | 30 texts, mostly literature | 386,616 letters | Letters |

**They agree well.** 90 of our 100 most frequent pairs are also in the 2010 study's top 100. We also counted two
smaller collections: [mixed texts](https://github.com/UniversalDependencies/UD_Ukrainian-IU) (96 of 100 pairs shared) and
[parliament speeches](https://github.com/UniversalDependencies/UD_Ukrainian-ParlaMint) (92 of 100).

**Do not use** the charts on Ukrainian Wikipedia for this. They count a word list, where every word appears once, not real text.

## Letters

Percent of all letters, capitals included.

| Letter | Our count | Genre range | Web | Wikipedia | Literature |
|---|---|---|---|---|---|
| о | 9.56 | 9.30-10.75 | 9.49 | 9.33 | 9.64 |
| а | 8.21 | 7.54-8.77 | 8.17 | 8.36 | 8.48 |
| н | 7.20 | 6.20-9.38 | 7.33 | 7.30 | 6.37 |
| и | 6.31 | 5.45-6.70 | 6.13 | 5.67 | 6.49 |
| і | 6.06 | 5.61-6.50 | 5.95 | 6.51 | 5.42 |
| в | 5.35 | 5.01-5.56 | 5.34 | 5.41 | 5.45 |
| т | 5.26 | 4.95-5.53 | 5.42 | 4.80 | 5.19 |
| р | 4.77 | 4.12-5.17 | 5.14 | 5.54 | 4.20 |
| е | 4.58 | 4.00-4.75 | 4.67 | 4.62 | 4.96 |
| с | 4.16 | 3.53-5.03 | 4.10 | 4.50 | 4.22 |
| к | 3.69 | 2.97-3.94 | 3.82 | 4.09 | 3.54 |
| л | 3.62 | 2.93-4.19 | 3.40 | 3.75 | 3.60 |
| у | 3.40 | 3.09-3.56 | 3.37 | 3.53 | 3.35 |
| д | 3.36 | 3.28-3.97 | 3.42 | 3.21 | 3.35 |
| м | 3.12 | 3.00-3.36 | 3.06 | 3.02 | 3.21 |
| п | 2.83 | 2.62-3.00 | 3.02 | 2.81 | 2.74 |
| я | 2.27 | 2.09-2.60 | 2.26 | 1.88 | 2.30 |
| з | 2.23 | 2.00-2.42 | 2.23 | 2.06 | 2.31 |
| ь | 1.74 | 1.53-1.90 | 1.72 | 1.78 | 1.78 |
| г | 1.60 | 1.51-1.75 | 1.57 | 1.57 | 1.66 |
| б | 1.54 | 1.13-1.93 | 1.58 | 1.60 | 1.94 |
| ч | 1.28 | 0.97-1.51 | 1.18 | 1.21 | 1.51 |
| х | 1.18 | 1.04-1.40 | 1.06 | 1.15 | 1.20 |
| й | 1.12 | 0.86-1.27 | 1.12 | 1.23 | 1.31 |
| ж | 0.92 | 0.56-1.03 | 0.88 | 0.70 | 1.00 |
| ц | 0.91 | 0.67-1.02 | 0.95 | 1.02 | 0.74 |
| ю | 0.90 | 0.81-1.06 | 0.84 | 0.70 | 0.99 |
| ї | 0.79 | 0.57-1.19 | 0.76 | 0.82 | 0.72 |
| ш | 0.73 | 0.49-0.89 | 0.70 | 0.65 | 0.92 |
| є | 0.57 | 0.43-0.90 | 0.59 | 0.46 | 0.62 |
| щ | 0.46 | 0.32-0.63 | 0.42 | 0.27 | 0.64 |
| ф | 0.30 | 0.11-0.49 | 0.35 | 0.40 | 0.13 |
| ґ | 0.016 | 0.001-0.035 | 0.006 | 0.020 | 0.020 |

- **Genre column:** lowest and highest share among the nine BrUK genres. Letters with a wide range, such as н, ф, ї and є, depend on the kind of text.
- **Capitals** are 2-3% of letters. The most common are П В С Н У in our count, and П В С У Н on the web.

## The special letters

| | How often in our count |
|---|---|
| **Ї** | 1 word in 23 contains it. Most common pairs: ої, ії, аї, їн, їх, її |
| Words ending in **-ії** | 1 word in 100 |
| The word **її** | 1 word in 370 |
| **Є** | 1 word in 30 contains it |
| **І** | Almost 1 word in 3 contains it |
| **Ґ** | 1 word in 1,100. About half are ґрунт (soil, ground) and related words. 192 of the 805 texts contain it |
| **Apostrophe** | 1 word in 126. Most common: в’я, м’я, б’є, з’я, п’я |

**Ґ depends on the period and the text.** It is 0.02% of letters in mostly literary texts and 0.006% on the web. Soviet spelling had no ґ:
[a novel printed in 1974](https://www.ram-verlag.eu/wp-content/uploads/2018/08/g18zeit.pdf) contains it once in 264,283 letters. The 2019 spelling rules
[allow ґ in foreign names](https://www.radiosvoboda.org/a/novyy-ukrayinskyy-pravopys-skrypnykivka-kharkivskyy/32960496.html) (Гете or Ґете) but do not require it. We found no study showing whether its use has grown since.

**Ї depends on the period too.** In [the same stories by Les Martovych](https://science.lpnu.ua/sites/default/files/journal-paper/2017/jun/2662/814ism2015min-300-309.pdf) it drops from 1.41% of characters in the
1903-05 printings to 0.37% in the 2011 edition, because older western spelling used it more.

**Which apostrophe do people type?** In the web data ’ (U+2019) and ' (U+0027) are both common, 0.76 and 0.55 per 1,000
letters. The "correct" letter ʼ (U+02BC) is almost absent at 0.007. Some of the first two are really quotation marks. All three must look right.

## Pairs

The 40 most frequent, per 1,000 pairs in our count:

| Pair | Per 1,000 | Pair | Per 1,000 | Pair | Per 1,000 | Pair | Per 1,000 |
|---|---|---|---|---|---|---|---|
| на | 16.3 | ні | 10.0 | ви | 8.6 | ри | 7.5 |
| ст | 13.6 | ва | 9.8 | ог | 8.3 | ід | 7.3 |
| ро | 13.1 | ра | 9.7 | ли | 8.2 | до | 7.3 |
| но | 11.7 | ві | 9.7 | ор | 8.1 | ть | 7.2 |
| ов | 11.6 | ан | 9.3 | не | 7.9 | ре | 6.9 |
| ти | 11.2 | ер | 9.3 | то | 7.8 | од | 6.9 |
| ни | 10.8 | ал | 9.2 | за | 7.7 | ат | 6.9 |
| ко | 10.7 | го | 9.1 | ом | 7.6 | нн | 6.8 |
| по | 10.3 | пр | 8.9 | ос | 7.5 | ла | 6.5 |
| та | 10.2 | ен | 8.6 | во | 7.5 | ав | 6.5 |

Full list: [data/ukrainian-pairs.csv](data/ukrainian-pairs.csv), the 480 pairs that make up 99% of the text.

| To cover this share of all pairs | You need |
|---|---|
| 50% | 66 pairs |
| 80% | 173 |
| 90% | 256 |
| 95% | 334 |
| 99% | 480 |

## What to kern first in our font

Frequency alone is not enough: на is the most common pair but needs no kerning. This list multiplies how often a pair occurs
by how much extra white space it has in our font, compared with нн, оо and но. [measured]

| | First to check |
|---|---|
| Lowercase | ст та го ти то ть ат ит га ту ті тр те ко ка от іт ку ут |
| Capital + lowercase | Та Ук То Ст Ко Го Те Ка Га Гр Ти Ро |

Punctuation was ranked by frequency only: и, и. а, і, у, я, о, в, lead. Also check у. г. т. р. ь. because of their shapes. [practice]

What stands out:
- **т is behind most of the list**, because of the empty space under its arms. That is normal: the sides of our т match four good
  Cyrillic fonts, and those fonts kern ст, ти, ть little or not at all. [measured]
- **Capitals and punctuation matter more.** The same fonts pull То, Уд, АТ, Го and Р. together strongly.
- Our font now kerns these pairs. See [what was fixed](5-our-font-todo.md#fixed).

### What others advise

- [Rentafont](https://rentafont.com.ua/blog/kirilicya-ta-latinka-v-ukrayinskij-movi) ranked Ukrainian pairs from the GRAC corpus for type designers. The advice is to kern the most frequent pairs
  first. By its count, making о, а and н 20% narrower shortens lines by 4.5%, but doing the same to ж, ш and щ saves only 1%. [opinion on what to do, counted numbers]
- [Just Another Foundry's list](https://github.com/justanotherfoundry/text-generator) of ranked kerning pairs has 701 Cyrillic ones. None contains ґ, є, і or ї, because its Cyrillic text is Russian.
  Do not rely on ready-made lists for Ukrainian.
- We found no published kerning list, ranked by frequency, that covers the Ukrainian letters. The one on this page is our own.

## How we counted

- Upper and lower case are merged, except in the capital + lowercase pairs. Pairs are counted inside words only.
- Words containing Russian-only letters (ё ъ ы э) are left out. There were 19.
- The range from sampling different texts is small: for example о is 9.50-9.62% and ї 0.76-0.82% (95% interval).
- BrUK is licensed CC BY-NC-SA 4.0. Only counts are stored here, no text.
