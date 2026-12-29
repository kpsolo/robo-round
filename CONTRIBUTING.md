# How to help

Robo Round is in progress, and help is welcome. You do not have to draw letters.

## Read it in your language

No native reader has reviewed the Ukrainian letters yet. If you read Ukrainian, set a few paragraphs on the
[page](https://kpsolo.github.io/robo-round/) and tell us what looks wrong: the shape of a letter, a gap, an accent.
Bulgarian and Serbian readers can help too: the local letter shapes exist in the sources but are switched off
([doc/5](doc/5-our-font-todo.md) says what is missing before they can be turned on).

## Report what looks off

Open an [issue](https://github.com/kpsolo/robo-round/issues) with:

- the text that shows the problem;
- a picture of it;
- the axis settings: weight, width, optical size, slant, roundness (the tester on the page shows them as CSS).

Known limits are listed in [doc/5](doc/5-our-font-todo.md); a report on one of them is still useful if you have a
new case.

## Change the sources

1. Read [AGENTS.md](AGENTS.md). It is short, and it holds the rules that keep 85 master drawings in step: change all
   masters the same way with a script, edit `robo-round/sources/` and never `build/`, keep the sharp design equal to
   the original Roboto Flex unless the change is meant for it.
2. Set up Python as the [README](README.md) says and run `tools/build.py`. It builds the font and runs every check.
3. Make the change, build, and look at the result in `build/tester.html`, also in the heaviest, lightest, narrowest
   and widest styles.
4. Update the docs the change touches (the table in AGENTS.md says which) and open a pull request. Say what you
   measured and what you did not check.

People who work with an AI coding agent can give it `AGENTS.md`; the working method for letter fixes is in
`.claude/skills/fix-font-letters/`.

## Licenses

By contributing you agree that your work is shared under the licenses in [LICENSES.md](LICENSES.md): changes to the
font under the SIL Open Font License 1.1, scripts under MIT, docs under CC BY 4.0. Add only material you have the
right to share that way. Pictures of other people's fonts do not belong in this repository.
