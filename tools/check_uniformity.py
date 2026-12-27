"""Look for uneven kerning: pairs that are spaced differently from pairs that look the same.

    python tools/check_uniformity.py BUILD.ttf [--pair KA] [--style "wght=600,opsz=144"] [--rond 100] [--top 12] [--strict]

Kerning is even when the same shapes always stand the same distance apart. The other checks compare a
build with an older one; this one compares the font with itself, in 38 styles, for every pair of Latin
letters and every pair of Ukrainian letters (5,295 pairs). It reports three kinds of problem:

1. Same shapes, different kerning. The sides that face each other are the same drawing (K A and К А, or
   n o and h o), but the kerning differs by more than SAME units. This is measured, not judged.
2. Almost touching. The letters come closer than TOUCH of the gap in "nn", and closer than half of what
   the pair has in Regular. Kerning cannot go below what the drawings allow, so these need a push.
3. Pushed too far. The pair has positive kerning of PUSH units or more, yet stands farther apart than
   LOOSE gaps of "nn" and than FAR times its share in Regular ("KA" stood 1.2 gaps apart in Bold at
   display size, three times its share in Regular).

--pair shows one pair in every style: kerning, closest distance, and the distance as a share of "nn".
--style looks at one style only and lists everything found there.
The exit code is 0 unless --strict is given: the list is for a person to read, and a real limit of the
drawings can stay on it. Kinds 2 and 3 skip the condensed Black display styles, where "nn" itself is
under 40 units and every pair is a special case.
"""
import argparse, itertools, math, sys
from collections import defaultdict
from multiprocessing import Pool
import uharfbuzz as hb
from check_cyrillic import points, shape

SAME = 12                      # units: kerning of identical shapes may differ by this much
TOUCH = 0.12                   # closest distance, as a share of the gap in "nn"
LOOSE, FAR, PUSH = 1.0, 2.5, 15
STEP, REACH = 24, 5            # height of a band, bands to look up and down
DEPTH, GRID = 300, 6           # how deep a side is compared, and how finely
LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"
CYRILLIC = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ", "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
STYLES = [{}] + [dict(zip(("opsz", "wght", "wdth"), x)) for x in itertools.product((8, 14, 144), (100, 400, 700, 1000), (25, 100, 151))
                 if x != (14, 400, 100)] + [{"wght": 600, "opsz": 144}, {"slnt": -10}]

def pairs():
    out = []
    for upper, lower in (LATIN, CYRILLIC):
        out += [a + b for a in upper for b in upper + lower] + [a + b for a in lower for b in lower]
    return out

def name(loc): return " ".join(f"{k} {v:g}" for k, v in loc.items()) or "Regular"

class Style:
    """Letters of one style: sides per band, kerning, distances."""
    def __init__(self, path, loc, rond):
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(path))); self.font.set_variations({**loc, "ROND": rond}); self.cache = {}
        self.nn = self.closest("nn")
    def sides(self, ch):
        if ch not in self.cache:
            gid = self.font.get_nominal_glyph(ord(ch)); left, right = {}, {}
            for x, y in points(self.font, gid):
                b = math.floor(y / STEP); left[b] = min(left.get(b, 9e9), x); right[b] = max(right.get(b, -9e9), x)
            self.cache[ch] = self.font.get_glyph_h_advance(gid), left, right
        return self.cache[ch]
    def kerning(self, text):
        return shape(self.font, text)[0][1] - shape(self.font, text, kern=False)[0][1]
    def gap(self, text, kern):
        """Closest distance from the bands. It can be a band too small, never too large."""
        (adv, _, right), (_, left, _) = self.sides(text[0]), self.sides(text[1]); best = 9e9
        for y, x in right.items():
            for d in range(-REACH, REACH + 1):
                q = left.get(y + d)
                if q is not None:
                    dx = q + adv + kern - x; best = min(best, dx if abs(d) < 2 else math.hypot(max(dx, 0), (abs(d) - 1) * STEP))
        return best
    def closest(self, text):
        """The real distance between the outlines of two letters."""
        (a, adv, _), (b, _, off) = shape(self.font, text); second = [(x + adv + off, y) for x, y in points(self.font, b)]
        return min(math.dist(p, q) for p in points(self.font, a) for q in second)
    def face(self, ch, right):
        """The side of a letter that meets its neighbour, as numbers. Equal numbers: the same drawing there."""
        adv, left, side = self.sides(ch); bands = range(-25, 75)
        if right: return tuple(round(min(DEPTH, adv - side[b]) / GRID) if b in side else -1 for b in bands)
        return tuple(round(min(DEPTH, left[b]) / GRID) if b in left else -1 for b in bands)

def study(job):
    path, loc, rond, texts = job; s = Style(path, loc, rond); kern = {t: s.kerning(t) for t in texts}
    groups = defaultdict(list)                             # 1. same shapes
    for t in texts: groups[s.face(t[0], True), s.face(t[1], False)].append(t)
    same = []
    for g in groups.values():
        values = sorted({kern[t] for t in g})
        if values[-1] - values[0] > SAME:
            by = defaultdict(list)
            for t in g: by[kern[t]].append(t)
            same.append((values[-1] - values[0], sorted(((v, sorted(x)) for v, x in by.items()), key=lambda x: -len(x[1]))))
    touch, loose = [], []
    if s.nn >= 40:
        for t in texts:
            g = s.gap(t, kern[t])
            if g < (TOUCH + 0.1) * s.nn or kern[t] >= PUSH and g > LOOSE * s.nn - STEP: g = s.closest(t)
            else: continue
            if g < TOUCH * s.nn: touch.append((round(g / s.nn, 2), t, round(g), round(kern[t])))
            elif kern[t] >= PUSH and g > LOOSE * s.nn: loose.append((round(g / s.nn, 2), t, round(g), round(kern[t])))
    return loc, round(s.nn), sorted(same, key=lambda x: -x[0]), sorted(touch), sorted(loose, reverse=True)

def one(job):
    path, loc, rond, text = job; s = Style(path, loc, rond)
    return loc, round(s.kerning(text)), round(s.closest(text)), round(s.nn)

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("font"); ap.add_argument("--rond", type=float, default=100, help="roundness to measure at (default 100)")
    ap.add_argument("--pair", help="show this pair in every style and stop"); ap.add_argument("--top", type=int, default=12, help="lines per list")
    ap.add_argument("--style", help='look at one style only, for example "wght=600,opsz=144"')
    ap.add_argument("--strict", action="store_true", help="exit with 1 if anything is listed"); ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    if a.pair:
        with Pool(a.jobs) as pool: rows = pool.map(one, [(a.font, loc, a.rond, a.pair) for loc in STYLES])
        print(f'"{a.pair}" at ROND {a.rond:g}\n{"style":28}{"kerning":>8}{"distance":>10}{"gap in nn":>11}{"share":>7}')
        for loc, k, d, nn in rows: print(f"{name(loc):28}{k:8}{d:10}{nn:11}{d / nn if nn else 0:7.2f}")
        return
    texts = pairs(); styles = STYLES
    if a.style: styles = [{k: float(v) for k, v in (x.split("=") for x in a.style.split(","))}]; a.top = 10 ** 6
    with Pool(a.jobs) as pool: out = pool.map(study, [(a.font, loc, a.rond, texts) for loc in styles], 1)
    regular = Style(a.font, {}, a.rond); share = {}
    def usual(t):                                          # the pair's distance in Regular, as a share of "nn"
        if t not in share: share[t] = regular.closest(t) / regular.nn
        return share[t]
    print(f"{len(texts)} pairs in {len(styles)} styles of {a.font} at ROND {a.rond:g}")
    seen, lines = defaultdict(list), []
    for loc, nn, same, _, _ in out:                        # the same group usually fails in many styles: list it once
        for spread, by in same: seen[tuple((tuple(x)) for _, x in by)].append((spread, name(loc), by))
    for found in sorted(seen.values(), key=lambda f: (-len(f), -max(x[0] for x in f))):
        spread, style, by = max(found); show = lambda x: " ".join(x[:6]) + (f" +{len(x) - 6}" if len(x) > 6 else "")
        lines.append(f"  {len(found):2} styles, worst in {style}: " + "  |  ".join(f"{v:+.0f}: {show(x)}" for v, x in by[:4]))
    print(f"\n1. Same shapes, different kerning (more than {SAME} units): {len(lines)} groups")
    print("\n".join(lines[:a.top * 2]) + (f"\n  ... and {len(lines) - a.top * 2} more" if len(lines) > a.top * 2 else ""))
    total = len(lines)
    for title, k, keep in ((f"2. Almost touching (closer than {TOUCH:.0%} of the gap in nn, and than half of Regular)", 3, lambda g, t: g < usual(t) / 2),
                           (f"3. Pushed too far (kerning of +{PUSH} or more, farther apart than {LOOSE:g} gap of nn and than {FAR:g} times its share in Regular)", 4, lambda g, t: g > FAR * usual(t))):
        rows = [(name(o[0]), o[1], [x for x in o[k] if keep(x[0], x[1])]) for o in out]; rows = [r for r in rows if r[2]]
        count = sum(len(r[2]) for r in rows); total += count
        print(f"\n{title}: {count} pairs in {len(rows)} styles")
        for style, nn, found in sorted(rows, key=lambda r: -len(r[2]))[:a.top]:
            print(f"  {style} (nn {nn}): {len(found)}: " + "  ".join(f"{t} {d} ({k:+d})" for _, t, d, k in found[:10 if a.top < 10 ** 6 else None]))
    print(f"\n{total} findings. Each line reads: pair, closest distance in units, (kerning).")
    sys.exit(bool(total) if a.strict else 0)

if __name__ == "__main__":
    main()
