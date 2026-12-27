"""Check Latin and Greek kerning in a built font.

    python tools/check_latin.py BUILD.ttf OLDER.ttf

OLDER is a build from before tools/latin_kerning.py. Every kerned pair in Regular is tested in every style:
- Regular itself (and its slanted and graded versions) must be spaced as before.
- Open pairs such as "P.", "AV" and "To" must be pulled together.
- A pair that Regular clearly pulls together must not be pushed apart, unless OLDER did so (hand-set display values).
- Kerning must not bring two letters closer than a fifth of the gap in "nn", unless they were as close before
  or are as close in Regular.
"""
import itertools, math, sys
from multiprocessing import Pool
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from check_cyrillic import points, shape

SAME = [{}, {"GRAD": -200}, {"GRAD": 150}, {"slnt": -10}]
LOCATIONS = SAME + [dict(zip(("opsz", "wght", "wdth"), x)) for x in itertools.product((8, 14, 144), (100, 400, 1000), (25, 100, 151)) if x != (14, 400, 100)] + \
            [{"opsz": 36, "wght": 700}, {"wght": 700}, {"wght": 550, "wdth": 75}, {"slnt": -10, "wght": 1000}, {"GRAD": 150, "wght": 1000}, {"opsz": 144, "wght": 700, "slnt": -10}]
MUST = "P. P, F. F, T. T, V. V, W. Y. Y, r. r, y. y, v. w. AV VA AW WA AY YA AT TA LT LV LY To Te Ta Tr Vo Va Ye Yo FA PA L’ A’".split()
STEP, REACH = 40, 6
KNOWN = {"F.", "F,"}                               # 0 in the original widest Black at display size

def pairs(path):
    """One pair of characters for each kerned (first class, second class or glyph) in the font at Regular."""
    font = TTFont(path); chars = {}
    for c, n in sorted(font.getBestCmap().items(), reverse=True): chars[n] = chr(c)
    seen, out = set(), []
    f = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    letters = [c for c in dict.fromkeys(chars.values()) if (c.isalpha() or c in "/\\.,:;-–—“”‘’«»‹›()[]{}?!*&@™®'\"") and not "\u0400" <= c <= "\u052f"]
    basic = [c for c in letters if c.isascii() or c in "–—’“«»‹›" or "\u0391" <= c <= "\u03c9"]
    return [a + b for a in basic for b in basic if abs(sum(x[1] for x in shape(f, a + b)) - sum(x[1] for x in shape(f, a + b, False))) >= 5]

def profile(f, gid):
    """Outermost points per horizontal band: right side and left side."""
    left, right = {}, {}
    for x, y in points(f, gid):
        b = math.floor(y / STEP); left[b] = min(left.get(b, 9e9), x); right[b] = max(right.get(b, -9e9), x)
    return right, left

def measure(path, loc, texts):
    f = hb.Font(hb.Face(hb.Blob.from_file_path(path))); f.set_variations(loc); cache, out = {}, {}
    single = {}
    for t in ["nn"] + texts:
        (a, adv, _), (b, _, off) = shape(f, t)
        if t[0] not in single: single[t[0]] = f.get_glyph_h_advance(a)
        for g in (a, b):
            if g not in cache: cache[g] = profile(f, g)
        gap = 9e9
        for y, x in cache[a][0].items():
            for d in range(-REACH, REACH + 1):
                q = cache[b][1].get(y + d)
                if q is not None:
                    dx = q + adv + off - x; gap = min(gap, dx if abs(d) < 2 or dx < 0 and abs(d) < 2 else math.hypot(max(dx, 0), (abs(d) - 1) * STEP))
        out[t] = (adv - single[t[0]], gap)
    return out

def exact(path, loc, text):
    """Real distance between two letters: the bands of measure() can be 40 units off."""
    f = hb.Font(hb.Face(hb.Blob.from_file_path(path))); f.set_variations(loc)
    (a, adv, _), (b, _, off) = shape(f, text); pb = [(x + adv + off, y) for x, y in points(f, b)]
    return min(math.dist(p, q) for p in points(f, a) for q in pb)

def check(job):
    new, old, loc, rond, texts = job; loc = {**loc, "ROND": rond}
    n, o = measure(new, loc, texts), measure(old, loc, texts); r = measure(new, {"ROND": rond}, texts)
    fails = []; limit = 2 if loc.get("opsz") == 144 and loc.get("wdth") == 25 else -1
    if {k: v for k, v in loc.items() if k != "ROND"} in SAME:
        moved = [t for t in texts if n[t][0] != o[t][0]]
        if moved: fails.append(f"{len(moved)} pairs moved: {moved[:8]}")
    loose = [t for t in MUST if n[t][0] > limit and not (t in KNOWN and loc.get("opsz") == 144 and loc.get("wdth") == 151)]
    if loose: fails.append("not kerned: " + " ".join(loose))
    apart = [(t, n[t][0]) for t in texts if r[t][0] <= -40 and n[t][0] >= 15 and o[t][0] < n[t][0]]
    if apart: fails.append(f"pushed apart: {apart[:8]}")
    nn, rn = n["nn"][1], r["nn"][1]
    close = sorted((round(n[t][1] / nn, 2), t) for t in texts if n[t][0] < min(0, o[t][0]) and n[t][1] < .2 * nn and n[t][1] / nn < r[t][1] / rn - .05)
    en = exact(new, loc, "nn")
    close = [(round(exact(new, loc, t) / en, 2), t) for _, t in close]; close = [x for x in close if x[0] < .2]
    if close: fails.append(f"{len(close)} too close: {close[:12]}")
    wrong = lambda m: sum(r[t][0] <= -40 and m[t][0] >= -5 for t in texts)
    return loc, fails, wrong(o), wrong(n)

def main():
    new, old = sys.argv[1:3]; texts = sorted(set(pairs(new)) | set(MUST))
    with Pool(8) as pool: out = pool.map(check, [(new, old, l, r, texts) for l in LOCATIONS for r in (0, 100)], 1)
    for loc, fails, *_ in out:
        if fails: print("FAIL", loc, "; ".join(fails))
    print(f"{len(out)} styles, {len(texts)} pairs; pairs that Regular pulls together but a style does not: {sum(x[2] for x in out)} before, {sum(x[3] for x in out)} now")
    bad = sum(bool(x[1]) for x in out); print("all good" if not bad else f"{bad} styles with problems"); sys.exit(bool(bad))

if __name__ == "__main__":
    main()
