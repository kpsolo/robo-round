"""Set a few Ukrainian pairs by measuring the drawings. Edits the sources in place. Run it last.

    python tools/ukrainian_pairs.py robo-round/sources/RoboRound.designspace [--check]

1. The apostrophe. In Regular a letter stands 0.9 of the gap in "nn" from the apostrophe. In bold styles
   the letters move together but the apostrophe did not: in Black it stood 1.4 gaps away. Every pair of
   a lowercase letter and an apostrophe (’ ' ʼ), on both sides, is pulled in until it stands as far away
   as in Regular, measured in gaps of "nn". Fixel does the same (0.68 stems in Bold, ours 0.95 before).
   Pairs with ї are left to ukrainian.py, which keeps the dots clear. A pair is never pushed apart, and
   never pulled closer than ROOM gaps of "nn", nor by more than MOST of the apostrophe's width. The round
   design draws ’ and ʼ lower (QUOTE_DROP in round_axis.py), so each pair is measured in both places and
   the nearer one counts.
2. у before ю. The gap after у looked smaller than the gap before it in "ку", because the arm of к
   opens to the right. у ю is pushed apart by EVEN gaps of "nn". к у is not pulled together: with sharp
   corners the tips of к and у are 9 to 30 units apart, and check_cyrillic.py fails if they come closer.

A pair written here replaces the group value for that pair, so it is written as the group value plus
the change. Safe to run again. --check only reports.
"""
import argparse, math, os, plistlib
import xml.etree.ElementTree as ET
from ukrainian import Master, polygon, OTHER_LOWER
from round_axis import QUOTE_DROP

APOSTROPHES = "quoteright quotesingle apostrophemod".split()
LETTERS = OTHER_LOWER + ["iukran", "ishort"]      # ї is handled by ukrainian.py
ROOM = 0.25                    # smallest distance to an apostrophe, in gaps of "nn"
EVEN = 0.045                   # push of у ю, in gaps of "nn"
MOST = 0.45                    # a pull is at most this share of the apostrophe's width
SMALL = 6                      # changes below this are not written

def points(m, n): return [q for c in m.contours(n) for q in polygon(c, 4)]

def distance(m, a, b, kern=0):
    """Closest distance of a pair. An apostrophe is also tried where the round design draws it, QUOTE_DROP lower."""
    shift = m.glyph(a)[0] + kern; best = 9e9
    for drop in (0, QUOTE_DROP) if a in APOSTROPHES[::2] or b in APOSTROPHES[::2] else (0,):
        first = [(x, y - drop * (a in APOSTROPHES)) for x, y in points(m, a)]
        second = [(x + shift, y - drop * (b in APOSTROPHES)) for x, y in points(m, b)]
        best = min(best, min(math.dist(p, q) for p in first for q in second))
    return best

def group_value(kerning, groups, a, b, ours):
    """What the pair gets from its groups, leaving out the values this script writes."""
    rows = [a] + [g for g, v in groups.items() if g.startswith("public.kern1.") and a in v]
    cols = [b] + [g for g, v in groups.items() if g.startswith("public.kern2.") and b in v]
    for r in rows:
        for c in cols:
            if (r, c) != (a, b) and c in kerning.get(r, {}): return kerning[r][c]
    return 0

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("designspace"); ap.add_argument("--check", action="store_true", help="report only")
    a = ap.parse_args(); root = os.path.dirname(os.path.abspath(a.designspace))
    ufos = list(dict.fromkeys(s.get("filename") for s in ET.parse(a.designspace).getroot().iter("source")))
    masters = [Master(os.path.join(root, u)) for u in ufos if os.path.exists(os.path.join(root, u, "kerning.plist"))]
    default = next(m for m in masters if m.ufo.endswith("RobotoFlex_wght400.ufo"))
    def load(m, name):
        with open(os.path.join(m.ufo, name), "rb") as f: return plistlib.load(f)
    marks = [x for x in APOSTROPHES if all(x in m for m in masters)]; letters = [x for x in LETTERS if all(x in m for m in masters)]
    pairs = [(l, q) for l in letters for q in marks] + [(q, l) for q in marks for l in letters]
    nn0 = distance(default, "en", "en"); k0, g0 = load(default, "kerning.plist"), load(default, "groups.plist")
    usual = {p: distance(default, *p, group_value(k0, g0, *p, pairs)) / nn0 for p in pairs}      # the share in Regular
    changed, report = 0, {}
    for m in masters:
        kerning, groups = load(m, "kerning.plist"), load(m, "groups.plist"); new = {r: dict(c) for r, c in kerning.items()}
        nn = distance(m, "en", "en"); name = os.path.basename(m.ufo)[11:-4]
        for p in pairs:
            base = group_value(kerning, groups, *p, pairs); now = distance(m, *p, base)
            pull = min(0, round(max(usual[p], ROOM) * nn - now)) if m is not default else 0
            mark = p[0] if p[0] in marks else p[1]
            pull = 0 if abs(pull) < SMALL else max(pull, -round(MOST * m.glyph(mark)[0]))
            if pull or p[1] in kerning.get(p[0], {}): new.setdefault(p[0], {})[p[1]] = base + pull
            if p in (("de", "quoteright"), ("quoteright", "ya")): report[name, p] = (base, pull)
        even = [("ka", "ucyr"), ("ucyr", "yu")]
        if all(x in m for x in ("ka", "ucyr", "yu")):
            step = round(EVEN * nn)
            step = 0 if step < SMALL else step
            for p, sign in zip(even, (0, 1)):
                base = group_value(kerning, groups, *p, even)
                if step or p[1] in kerning.get(p[0], {}): new.setdefault(p[0], {})[p[1]] = base + sign * step
            report[name, "ку"] = step
        if new != kerning:
            changed += 1
            if not a.check:
                with open(os.path.join(m.ufo, "kerning.plist"), "wb") as f: plistlib.dump(new, f, sort_keys=True)
    print(f"{len(pairs)} apostrophe pairs and 2 pairs of у in {len(masters)} masters; {changed} kerning files {'would change' if a.check else 'changed'}")
    for name in ("wght400", "wght1000", "opsz144_wght700", "wdth25"):
        if (name, "ку") in report: print(f"  {name:18} д’ {report[name, ('de', 'quoteright')]}  ’я {report[name, ('quoteright', 'ya')]}  (group value, change);  ую +{report[name, 'ку']}")

if __name__ == "__main__":
    main()
