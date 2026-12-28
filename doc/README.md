# Font notes: Ukrainian and Cyrillic

Notes for drawing and building our font, with a focus on Ukrainian and on how the same
Cyrillic letters are drawn differently in different countries.

| Page | Read it when you want to know |
|---|---|
| [1. Ukrainian](1-ukrainian.md) | What Ukrainian text needs: Ґ Є І Ї, apostrophe, quotes, stress, history |
| [2. Regional forms](2-regional-forms.md) | How Bulgarian, Serbian, Macedonian and other forms differ |
| [3. Drawing Cyrillic](3-drawing-cyrillic.md) | How to draw and space the letters, and common mistakes |
| [4. Building a font](4-building-fonts.md) | Masters, language features, metrics, testing, licensing |
| [5. To do in our font](5-our-font-todo.md) | What our font is missing today, in priority order |
| [6. Letter frequency](6-letter-frequency.md) | How often each Ukrainian letter and pair occurs, and what to kern first |
| [7. Decisions](7-decisions.md) | Why the project is built this way, and what was rejected |
| [8. Fix log](8-fix-log.md) | Every fix with numbers before and after, and lessons from mistakes |
| [9. Repository and scripts](9-repo-and-scripts.md) | Where things are, what each script does, in which order to run them |
| [Visual references](references/README.md) | Pictures of other round fonts to compare with ours. Not for publishing |

Pages 1 to 4 and 6 are knowledge. Pages 5, 7 and 8 are the project's memory: keep them current with every change.
Rules for working in the repository are in [AGENTS.md](../AGENTS.md).

## How far to trust each point

- **Linked statements** come from the page they link to.
- **[measured]** means checked directly in font files on 27 December 2026.
- **[practice]** means common type-design craft with no source checked here. Treat it as a
  starting point and trust your eye, and a native reader, over the rule.
- **[opinion]** means one designer's view.

A native Ukrainian reader should review the Ukrainian page, and a Bulgarian and a Serbian
reader their own forms, before a public release.

## Worth reading, not used here

These looked relevant but could not be opened while writing, so nothing here relies on them.

- Dubnevych and Selmenska, on designing ґ, є and ї: <https://pvs.uad.lviv.ua/static/media/1-91/4.pdf>
- Thesis on the revival of Ukrainian type design: <https://repositorio-aberto.up.pt/bitstream/10216/169193/2/737575.1.pdf>
- What You Need to Know When Making Cyrillic Typefaces: <https://medium.com/type-thursday/what-you-need-to-know-when-making-cyrillic-typefaces-f8957a04ad94>

The images use our font and four open-licensed (OFL) fonts: Commissioner, Geologica, Nunito Sans and
Noto Serif Italic.
