"""Give Cyrillic letters the kerning of the Latin letters they resemble. Edits the sources in place.

    python tools/cyrillic_kerning.py round-sans/sources/RoundSans.designspace [--check]

Roboto Flex has kerning for Latin but none for Cyrillic. Each Cyrillic group below takes the values
of the Latin group whose side has the same shape. Latin kerning is not touched.

Run latin_kerning.py first: it repairs most of the faults below. This script still guards against them.

Latin kerning outside Regular has faults that Cyrillic must not inherit:
- Many masters lack some pairs, and the compiler reads a missing pair as 0: "P." is not kerned in Black.
- A few corner masters push apart pairs that Regular pulls together ("P." is +274 in thin condensed).
Values that are missing or implausible are estimated: the Regular value, scaled by how much the similar
good pairs of that master differ from Regular. Faulty corner masters are not used at all; their scale
is the product of the scales of the single-axis masters (weight x width x optical size).
An estimate is never stronger than Regular. In Black at display size (opsz 144) it is halved for
punctuation: letters there are very tight, and the original "P." is also much weaker (-90, not -274).
In the condensed one, where letters almost touch, every estimate is cut to 0.3.

Safe to run again; run it again after changing Latin kerning. --check only reports.
"""
import argparse, os, plistlib
import xml.etree.ElementTree as ET
from math import prod
from statistics import median

DEFAULT = "RobotoFlex_wght400.ufo"
# Latin row (first in the pair) -> Cyrillic letters with the same right side
FIRST = {"T_UC": "Te Ghe Gheup", "Y_UC": "Ucyr", "A_UC": "Acyr", "K_UC": "Ka Zhe", "C_UC": "Es Ieukran", "D_UC": "Ocyr Yu Ecyr",
         "LeftStraight_UC": "En Icyr Pe Em Sha El Ya Che Iukran Ishort", "P": "Er", "X": "Ha",
         "a_LC": "acyr", "o_LC": "ocyr yu ecyr", "b_LC": "er soft", "c_LC": "es ieukran", "e_LC": "ie io", "gamma": "ucyr",
         "r_LC": "te ghe gheup", "k_LC": "ka zhe", "x": "ha"}
# Latin column (second in the pair) -> Cyrillic letters with the same left side
SECOND = {"A_UC": "Acyr", "CG_UC": "Ocyr Es Ieukran", "T_UC": "Te", "Y_UC": "Ucyr", "X": "Ha",
          "a_LC": "acyr ya el de", "alpha": "es ie io ieukran", "o_LC": "ocyr", "gamma": "ucyr", "s_LC": "ze ecyr",
          "mnpr_LC": "en icyr pe er ka ve ghe gheup em tse sha shcha yu soft", "u_LC": "che", "x": "ha zhe"}
PUNCT_FIRST = "comma minute emdash".split()
PUNCT_SECOND = "comma colon minute emdash guillemotleft guillemotright parens".split()
# Cyrillic pairs with no direct Latin match -> the Latin pair to use.
# т and о are symmetrical, so "от" is "то" mirrored. Latin k is kerned before c and e but not o.
EXTRA = {("o_LC", "te"): ("r_LC", "o_LC"), ("b_LC", "te"): ("r_LC", "o_LC"), ("k_LC", "o_LC"): ("k_LC", "alpha")}
# Never kerned: У has a tail at the bottom left, unlike Y, and it would run into А.
SKIP = {("A_UC", "Y_UC")}
# Part of the Latin value to use.
# "T»" is so strong in the original that it touches in bold condensed.
PART = {("T_UC", "guillemotright"): 0.5, ("T_UC", "guillemotleft"): 0.5}


def key(side, name, groups):
    full = f"public.kern{side}.{name}"
    return full if full in groups else name

def cyr(side, name): return f"public.kern{side}.cyr_{name}"

def kind(name):
    return "punct" if name in PUNCT_FIRST + PUNCT_SECOND else "upper" if name.endswith("_UC") or name in "PX" else "lower"

def is_upper(name): return kind(name) == "upper"

def latin(kerning, groups):
    """The Latin values this script reads: {(row, column): value}."""
    rows, cols = list(FIRST) + PUNCT_FIRST, list(SECOND) + PUNCT_SECOND
    found = {(r, c): kerning.get(key(1, r, groups), {}).get(key(2, c, groups)) for r in rows for c in cols}
    return {p: v for p, v in found.items() if v is not None}

def plausible(v, b):
    """Same direction as Regular and not much stronger."""
    return 0 <= v * (1 if b > 0 else -1) <= 1.25 * abs(b) + 10 if b else abs(v) <= 30

def faulty(values, base):
    return any(abs(base.get(p, 0)) >= 60 and v * base[p] < 0 and abs(v) >= 20 for p, v in values.items())

def make_scale(values, base):
    """How strong this master's kerning is compared with Regular, for a (row, column)."""
    known = {p: v / base[p] for p, v in values.items() if abs(base.get(p, 0)) >= 20}
    def scale(r, c):
        for need, test in ((3, lambda a, b: a == r and kind(b) == kind(c)), (3, lambda a, b: kind(a) == kind(r) and kind(b) == kind(c)), (1, lambda a, b: True)):
            found = [v for (a, b), v in known.items() if test(a, b)]
            if len(found) >= need: return median(found)
        return 1
    return scale

def apply(groups, kerning, base, values, scale, where):
    """groups, kerning: one master. base: Latin values of Regular. values: the usable ones of this master."""
    g = {k: v for k, v in groups.items() if ".cyr_" not in k}
    k = {a: {b: v for b, v in row.items() if ".cyr_" not in b} for a, row in kerning.items() if ".cyr_" not in a}
    rows, cols = list(FIRST) + PUNCT_FIRST, list(SECOND) + PUNCT_SECOND
    heavy = where.get("opsz") == 1 and where.get("wght") == 1000; narrow = heavy and where.get("wdth") == 25
    filled = 0
    def value(r, c):
        nonlocal filled
        if (r, c) in values: return round(values[r, c])
        filled += 1
        return round(base[r, c] * min(1, scale(r, c)) * (0.3 if narrow else 0.5 if heavy and "punct" in (kind(r), kind(c)) else 1))

    pairs = [((r, c), (r, c)) for r in rows for c in cols
             if not (r in PUNCT_FIRST and c in PUNCT_SECOND) and not (kind(r) == "lower" and is_upper(c)) and (r, c) not in EXTRA and (r, c) not in SKIP]
    new = {}
    for (r, c), source in pairs + list(EXTRA.items()):
        if not base.get(source): continue
        a = key(1, r, g) if r in PUNCT_FIRST else cyr(1, r)
        b = key(2, c, g) if c in PUNCT_SECOND else cyr(2, c)
        new.setdefault(a, {})[b] = round(value(*source) * PART.get((r, c), 1))
    for side, table in ((1, FIRST), (2, {**SECOND, "te": "te"})):
        for name, letters in table.items():
            taken = {n for x, v in g.items() if x.startswith(f"public.kern{side}.") for n in v} & set(letters.split())
            if taken: raise SystemExit(f"already in a group: {sorted(taken)}")
            g[cyr(side, name)] = letters.split()
    for a, row in new.items(): k[a] = {**k.get(a, {}), **row}
    return g, k, filled


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("designspace"); ap.add_argument("--check", action="store_true", help="report only")
    a = ap.parse_args(); root = os.path.dirname(os.path.abspath(a.designspace))
    def load(*p):
        with open(os.path.join(root, *p), "rb") as f: return plistlib.load(f)
    tree = ET.parse(a.designspace).getroot()
    where = {}
    for s in tree.iter("source"):
        if os.path.exists(os.path.join(root, s.get("filename"), "kerning.plist")):
            loc = {d.get("name"): float(d.get("xvalue")) for d in s.iter("dimension")}
            where.setdefault(s.get("filename"), loc)
    ufos = list(where); files = {u: (load(u, "groups.plist"), load(u, "kerning.plist")) for u in ufos}
    regular = next(u for u in ufos if u.endswith(DEFAULT)); base = latin(files[regular][1], files[regular][0])
    where = {u: {n: v for n, v in loc.items() if v != where[regular].get(n, 0)} for u, loc in where.items()}
    values, scales, bad = {}, {}, []
    for u in ufos:
        v = latin(files[u][1], files[u][0])
        if faulty(v, base): bad.append(u); values[u] = {}; continue
        values[u] = {p: x for p, x in v.items() if plausible(x, base.get(p, 0))}; scales[u] = make_scale(values[u], base)
    for u in bad:
        parts = [scales[o] for n, x in where[u].items() for o in ufos if o in scales and where[o] == {n: x}]
        scales[u] = lambda r, c, parts=parts: prod(min(1, f(r, c)) for f in parts)
    wanted = {n for t in (FIRST, SECOND) for v in t.values() for n in v.split()} | {"te"}
    out, filled = [], 0
    for u in ufos:                                    # work everything out before writing anything
        missing = wanted - set(load(u, "glyphs", "contents.plist"))
        if missing: raise SystemExit(f"{u}: no glyph {sorted(missing)}")
        old = files[u]; g, k, n = apply(*old, base, values[u], scales[u], where[u]); filled += n
        out += [(os.path.join(root, u, f), new) for f, was, new in (("groups.plist", old[0], g), ("kerning.plist", old[1], k)) if was != new]
    if not a.check:
        for path, data in out:
            with open(path, "wb") as f: plistlib.dump(data, f, sort_keys=True)
    if a.check: print("faulty Latin kerning:", ", ".join(os.path.basename(u)[11:-4] for u in bad))
    print(f"{len(ufos)} masters; {len(bad)} with faulty Latin kerning; {filled} values estimated; {len(out)} files {'would change' if a.check else 'changed'}")

if __name__ == "__main__":
    main()
