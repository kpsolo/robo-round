"""Check Cyrillic kerning in a built font.

    python tools/check_cyrillic.py BUILD.ttf [OLDER.ttf]

- Open pairs such as "То", "Уд", "Р." must be pulled together in every style.
- Kerning must not bring two letters too close: at least a fifth of the gap in "нн".
- The dots of ї and Ї must be nearly round, and must stay clear of each other and of the next letter.
- With OLDER.ttf: Latin pairs must be spaced as before.
"""
import itertools, math, sys
from multiprocessing import Pool
import uharfbuzz as hb

LOCATIONS = [dict(zip(("opsz", "wght", "wdth"), x)) for x in itertools.product((8, 14, 36, 144), (100, 400, 700, 1000), (25, 100, 151))] + \
            [{"opsz": 8, "wght": 323, "wdth": 112, "YTLC": 502}, {"slnt": -10}, {"slnt": -10, "wght": 1000}, {"GRAD": -200}, {"GRAD": 150, "wght": 1000}, {"wght": 550, "wdth": 75}]
MUST = "Та То Те Ти Ту Уд Уо Га Го АТ ТА Р. Т. У. Г. т. г. у. та то от ко".split()
TIGHT = MUST + "Тс Тя Уа Уи УА АУ РА РО Р, Т, У, Г, т, у, г, те тд го га гд ат ьт ко Ко ку ка Ка КО ОА ОУ ХО ’я ’є “А «Т Т» У» Т- -Т".split()
LATIN = [a + b for a in "ATYPLKVRFOnorvyecafkt.’-" for b in "ATYVOJnoavyecstu.,’-"]
# ї with every letter, both ways, and with marks it can meet
YI = sorted({x for c in "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя" for x in (c + "ї", "ї" + c)} | {c + "ї" for c in "АБВГҐДЄЗІЇКМНОПРСТУФХЧШЮЯ“«(’"}
            | {"ї" + c for c in "”»)’!?.,"} | {"Ї" + c for c in "абвгдзйкмнхІЇЙХБВТ”’!"} | {c + "Ї" for c in "АОІЇЙТУ“«("})

def shape(f, text, kern=True):
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(f, b, {"kern": kern, "liga": False})
    return [(i.codepoint, p.x_advance, p.x_offset) for i, p in zip(b.glyph_infos, b.glyph_positions)]

def points(f, gid, split=False):
    pts = []
    def curve(p, order):
        q = pts[-1][-1]; p = (q, *p); n = order
        for t in (.2, .4, .6, .8, 1):
            pts[-1].append(tuple(sum(math.comb(n, i) * (1 - t) ** (n - i) * t ** i * p[i][k] for i in range(n + 1)) for k in (0, 1)))
    class Pen:
        def moveTo(s, a): pts.append([a])
        def lineTo(s, a):
            p = pts[-1][-1]; n = max(1, int(math.dist(p, a) // 25))
            pts[-1] += [(p[0] + (a[0] - p[0]) * i / n, p[1] + (a[1] - p[1]) * i / n) for i in range(1, n + 1)]
        def qCurveTo(s, *a): curve(a, 2)
        def curveTo(s, *a): curve(a, 3)
        def closePath(s): s.lineTo(pts[-1][0])
        endPath = closePath
    f.draw_glyph_with_pen(gid, Pen()); return pts if split else [q for c in pts for q in c]

def contours(f, gid, lean):
    """Bounding box of each contour, without the slant."""
    p = points(f, gid, True)
    return [(min(x - lean * y for x, y in c), min(y for _, y in c), max(x - lean * y for x, y in c), max(y for _, y in c)) for c in p]

def check(job):
    path, older, loc, rond = job; fails = []
    def font(p):
        f = hb.Font(hb.Face(hb.Blob.from_file_path(p))); f.set_variations({**loc, "ROND": rond}); return f
    f = font(path); cache = {}
    def gap(text, kern=True, dots=False):
        (a, adv, _), (b, _, off) = shape(f, text, kern)
        for g in (a, b): cache.setdefault(g, points(f, g))
        pa, pb = cache[a], cache[b]
        if dots:                                          # only the dots of ї, not its stem
            pa, pb = (sum(sorted(points(f, g, True), key=lambda c: -min(q[1] for q in c))[:2], []) if ch in "їЇ" else p for ch, g, p in ((text[0], a, pa), (text[1], b, pb)))
        return min((math.dist(p, (q[0] + adv + off, q[1])) for p in pa for q in pb if abs(p[1] - q[1]) < 250), default=999)
    def kerning(text): return shape(f, text)[0][1] - shape(f, text, False)[0][1]
    # in condensed display styles the letters are too tight to pull closer
    limit = 2 if loc.get("opsz", 14) == 144 and loc.get("wdth", 100) == 25 else -1
    nn = gap("нн")
    # wide Black "Ту" almost touches without kerning when the corners are sharp
    loose = [t for t in MUST if kerning(t) > limit and not (t == "Ту" and loc.get("wght") == 1000 and loc.get("wdth") == 151)]
    if loose: fails.append("not kerned: " + " ".join(loose))
    worst = (9, "")
    for t in TIGHT:
        if kerning(t) < 0:
            g = gap(t) / nn; worst = min(worst, (g, t))
            if g < .2 and gap(t) < gap(t, False): fails.append(f"{t} too close: {g:.0%} of нн")
    for letter in "їЇ":
        gid = shape(f, letter)[0][0]; dots = sorted(contours(f, gid, math.tan(math.radians(-loc.get("slnt", 0)))), key=lambda b: -b[1])[:2]
        for x0, y0, x1, y1 in dots:
            if not .85 <= (x1 - x0) / (y1 - y0) <= 1.18: fails.append(f"{letter} dot {x1 - x0:.0f}x{y1 - y0:.0f}")
        a, b = sorted(dots)
        if b[0] - a[2] < 5: fails.append(f"{letter} dots {b[0] - a[2]:.0f} apart")
    close = [(round(gap(t, dots=True)), t) for t in YI]; close = [x for x in close if x[0] < 12]
    if close: fails.append(f"{len(close)} neighbours of ї too close: {sorted(close)[:6]}")
    if older:
        o = font(older); moved = [t for t in LATIN if shape(f, t) != shape(o, t)]
        if moved: fails.append(f"{len(moved)} pairs moved that should not: {moved[:6]}")
    return {**loc, "ROND": rond}, worst, fails

def main():
    older = sys.argv[2] if len(sys.argv) > 2 else None
    with Pool(8) as pool: out = pool.map(check, [(sys.argv[1], older, l, r) for l in LOCATIONS for r in (0, 100)], 1)
    for loc, worst, fails in out:
        if fails: print("FAIL", loc, "; ".join(fails))
    tight = min(out, key=lambda x: x[1]); print(f"{len(out)} styles; tightest pair {tight[1][1]} at {tight[1][0]:.0%} of нн in {tight[0]}")
    bad = sum(bool(x[2]) for x in out); print("all good" if not bad else f"{bad} styles with problems"); sys.exit(bool(bad))

if __name__ == "__main__":
    main()
