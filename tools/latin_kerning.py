"""Repair the Latin and Greek kerning of Roboto Flex outside Regular. Edits the sources in place.

    python tools/latin_kerning.py round-sans/sources/RoundSans.designspace [--check]

Regular is complete and is never changed. Two faults are repaired in the other masters:
1. Missing pairs. Most masters lack about 485 of Regular's 710 pairs, and the compiler reads them as 0.
   If the master kerns the plain letters (A?) but not their group (all accented A + ?), the group takes
   that value. Otherwise the value is estimated: the Regular value, scaled by how much similar pairs of
   that master differ from Regular.
2. Bad corners. Some corner masters were calculated from masters with missing pairs, which gave values
   such as minus Regular ("P." +274). In these masters a value is replaced if it is far from what the
   single-axis masters (weight, width, optical size) predict together, within the range of those masters.
All other original values stay, including the hand-set ones at display size, except the few in SET:
values the owner chose from pictures (doc/7-decisions.md).

An estimate is never stronger than Regular. In Black at display size it is halved next to punctuation,
and in the condensed one, where letters almost touch, it is cut to 0.3. Then the drawings are measured:
an added value may not bring any two letters of the pair closer than a quarter of the gap in "nn", or than
in Regular if they are closer there. Heavy letters start closer together, so they often need less kerning.

Safe to run again. Run cyrillic_kerning.py after it. --check only reports.
"""
import argparse, math, os, plistlib, re
import xml.etree.ElementTree as ET
from collections import Counter
from math import prod
from multiprocessing import Pool
from statistics import median
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ufoLib import UFOReader

DEFAULT = "RobotoFlex_wght400.ufo"
OURS = re.compile(r"\.cyr_")                       # groups made by cyrillic_kerning.py

# master -> {(first, second): value}. Chosen by eye, see doc/7-decisions.md D21.
SET = {"opsz144_wght700": {("public.kern1.K_UC", "public.kern2.A_UC"): 5}}    # was 60: "KA" stood 190 apart, wider than "nn"

STEP, REACH, ROOM = 30, 8, 0.25                     # height of a band, bands to look up and down, smallest gap

class Drawings:
    """Measures the gap between letters in one master."""
    def __init__(self, path):
        self.glyphs = UFOReader(path, validate=False).getGlyphSet(); self.cache = {}; self.nn = self.gap("n", "n", 0)
    def sides(self, name):
        if name in self.cache: return self.cache[name]
        pen = DecomposingRecordingPen(self.glyphs); glyph = self.glyphs[name]; glyph.draw(pen); left, right = {}, {}; last = start = None
        def add(x, y):
            b = math.floor(y / STEP); left[b] = min(left.get(b, 9e9), x); right[b] = max(right.get(b, -9e9), x)
        def bend(pts):
            n = len(pts) - 1; steps = max(4, int(math.dist(pts[0], pts[-1]) / STEP * 2))
            for i in range(steps + 1):
                u = i / steps; add(*(sum(math.comb(n, j) * (1 - u) ** (n - j) * u ** j * q[k] for j, q in enumerate(pts)) for k in (0, 1)))
        for op, a in pen.value:
            if op == "moveTo": start = last = a[0]
            elif op == "lineTo": bend([last, a[0]]); last = a[0]
            elif op == "curveTo": bend([last, *a]); last = a[-1]
            elif op == "qCurveTo":
                if a[-1] is None: a = (*a[:-1], a[0]); last = last or a[0]
                for i, q in enumerate(a[:-1]):
                    end = a[-1] if i == len(a) - 2 else ((q[0] + a[i + 1][0]) / 2, (q[1] + a[i + 1][1]) / 2)
                    bend([last, q, end]); last = end
                if len(a) == 1: bend([last, a[0]]); last = a[0]
            elif last != start: bend([last, start]); last = start
        self.cache[name] = glyph.width, left, right; return self.cache[name]
    def gap(self, a, b, kern):
        width, _, right = self.sides(a); left = self.sides(b)[1]; best = 9e9
        for y, x in right.items():
            for d in range(-REACH, REACH + 1):
                if y + d in left:
                    dx = left[y + d] + width + kern - x; best = min(best, dx if abs(d) < 2 else math.hypot(max(dx, 0), (abs(d) - 1) * STEP))
        return best

def ease(job):
    """Weaken the added values that bring letters too close. added: {pair: (value, [(first, second, ratio in Regular)])}"""
    path, added = job; m = Drawings(path); out = {}
    for p, (v, letters) in added.items():
        for a, b, ratio in letters:
            room = min(ROOM, ratio) * m.nn
            while v < 0 and m.gap(a, b, v) < room: v = min(0, v + 4)
        out[p] = v
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("designspace"); ap.add_argument("--check", action="store_true", help="report only")
    a = ap.parse_args(); root = os.path.dirname(os.path.abspath(a.designspace))
    def load(*p):
        with open(os.path.join(root, *p), "rb") as f: return plistlib.load(f)
    where = {}
    for s in ET.parse(a.designspace).getroot().iter("source"):
        if os.path.exists(os.path.join(root, s.get("filename"), "kerning.plist")):
            where.setdefault(s.get("filename"), {d.get("name"): float(d.get("xvalue")) for d in s.iter("dimension")})
    regular = next(u for u in where if u.endswith(DEFAULT)); home = where[regular]
    where = {u: {n: v for n, v in loc.items() if v != home.get(n, 0)} for u, loc in where.items()}
    groups = load(regular, "groups.plist")

    drawn = set(load(regular, "glyphs", "contents.plist"))
    chars = {}                                      # glyph -> its character, for the kind of letter
    for n, f in load(regular, "glyphs", "contents.plist").items():
        with open(os.path.join(root, regular, "glyphs", f), encoding="utf-8") as x: m = re.search(r'<unicode hex="(\w+)"', x.read())
        if m: chars[n] = chr(int(m[1], 16))
    cyrillic = {n for n, c in chars.items() if "\u0400" <= c <= "\u052f"} | {"yi_yi"}
    row = {n: g for g, v in groups.items() if g.startswith("public.kern1.") and not OURS.search(g) for n in v}
    col = {n: g for g, v in groups.items() if g.startswith("public.kern2.") and not OURS.search(g) for n in v}
    members = lambda x: groups.get(x, [x])
    def kind(x):
        c = next((chars[n] for n in members(x) if n in chars), "")
        return "upper" if c.isupper() or ".smcp" in x else "lower" if c.isalpha() else "punct"
    def ours(x): return bool(OURS.search(x)) or x in cyrillic
    def wider(p): return ((p[0], col.get(p[1])), (row.get(p[0]), p[1]), (row.get(p[0]), col.get(p[1])))
    def value(k, p): return next((k[q] for q in (p, *wider(p)) if q in k), 0)

    kerning = {u: {(r, c): v for r, line in load(u, "kerning.plist").items() for c, v in line.items() if not ours(r) and not ours(c)} for u in where}
    base = kerning[regular]
    strong = [p for p, v in base.items() if abs(v) >= 60]
    bad = [u for u in where if sum(p in kerning[u] and kerning[u][p] * base[p] < 0 and "slash" not in p[0] + p[1] for p in strong) >= 30]

    def make_scale(k):
        """How strong this master's kerning is compared with Regular, for a pair."""
        known = [(p, k[p] / v) for p, v in base.items() if abs(v) >= 20 and 0 <= k.get(p, -v) / v <= 2.5]
        kinds = {p: (kind(p[0]), kind(p[1])) for p, _ in known}
        def scale(p):
            want = kind(p[0]), kind(p[1])
            for test in (lambda q: q[0] == p[0] and kinds[q][1] == want[1], lambda q: kinds[q] == want, lambda q: True):
                found = [r for q, r in known if test(q)]
                if len(found) >= 3: return median(found)
            return 1
        return scale
    scales = {u: make_scale(kerning[u]) for u in where if u not in bad}
    singles = {u: [o for n, x in where[u].items() for o in scales if where[o] == {n: x}] for u in bad}

    plain = lambda x: [n for n in members(x) if chars.get(n, "") and (chars[n].isascii() or chars[n] in "–—’“«»‹›" or "\u0391" <= chars[n] <= "\u03c9")] or [n for n in members(x) if n in drawn][:1]
    model = Drawings(os.path.join(root, regular)); ratios = {}
    def letters(p):
        if p not in ratios: ratios[p] = [(x, y, model.gap(x, y, value(base, (x, y))) / model.nn) for x in plain(p[0]) for y in plain(p[1])]
        return ratios[p]

    count, jobs = Counter(), []
    for u, old in kerning.items():
        if u == regular: continue
        loc = where[u]; heavy = loc.get("opsz") == 1 and loc.get("wght") == 1000; k = dict(old)
        def estimate(p):
            s = prod(min(1, scales[o](p)) for o in singles[u]) if u in bad else min(1, scales[u](p))
            return round(base[p] * s * (0.3 if heavy and loc.get("wdth") == 25 else 0.5 if heavy and "punct" in (kind(p[0]), kind(p[1])) else 1))
        if u in bad:
            for p, v in old.items():
                near = [value(kerning[o], p) for o in singles[u]]; b = value(base, p)
                if p in base and any(p not in kerning[o] for o in singles[u]): expect = estimate(p) if abs(b) else 0
                elif b: expect = round(min(max(near), max(min(near), b * prod(max(0, x / b) for x in near))))
                else: expect = round(median(near)) if near else v
                if abs(v - expect) > max(8, .5 * abs(expect)): k[p] = expect; count["replaced"] += 1
        for p, b in base.items():
            if p in old or not b or any(q in old for q in wider(p)): continue
            own = sorted((len(x) + len(y), x, y) for x in members(p[0]) + [p[0]] for y in members(p[1]) + [p[1]] if (x, y) in old)
            k[p] = old[own[0][1:]] if own else estimate(p)
            count["taken from the plain letters" if own else "estimated"] += 1
        new = {p: v for p, v in k.items() if old.get(p) != v}
        # a letter with its own value in this master does not use the value of its group
        if new: jobs.append((u, new, {p: (v, [x for x in letters(p) if x[:2] == p or x[:2] not in k]) for p, v in new.items() if v < 0}))
    with Pool(8) as pool: eased = pool.map(ease, [(os.path.join(root, u), added) for u, _, added in jobs], 1)
    out = []
    for (u, new, added), soft in zip(jobs, eased):
        count["weakened to keep a gap"] += sum(added[p][0] != v for p, v in soft.items())
        data = load(u, "kerning.plist")
        for (r, c), v in {**new, **soft}.items(): data.setdefault(r, {})[c] = v
        out.append((os.path.join(root, u, "kerning.plist"), data))
    for u in where:                                  # values set by hand
        path = os.path.join(root, u, "kerning.plist"); data = next((d for q, d in out if q == path), None)
        for (r, c), v in SET.get(os.path.basename(u)[11:-4], {}).items():
            if data is None: data = load(u, "kerning.plist")
            if data.get(r, {}).get(c) != v:
                data.setdefault(r, {})[c] = v; count["set by hand"] += 1
                if all(q != path for q, _ in out): out.append((path, data))
    if not a.check:
        for path, data in out:
            with open(path, "wb") as f: plistlib.dump(data, f, sort_keys=True)
    if a.check: print("bad corners:", ", ".join(os.path.basename(u)[11:-4] for u in bad))
    print(f"{len(where)} masters; {len(bad)} bad corners; {dict(count)}; {len(out)} files {'would change' if a.check else 'changed'}")

if __name__ == "__main__":
    main()
