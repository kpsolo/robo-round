"""Give every contour the same start point in all masters. Edits the sources in place.

    python tools/fix_start_points.py robo-round/sources/RoboRound.designspace [--check]

A font can only blend two masters if point 1 of a contour is the same corner in both. In the original
Roboto Flex a few contours start one corner further in a few masters (the stem of ї in the light, narrow,
small-size masters, an arm of Ж, a bar of the ruble sign, the dot of the exclamation mark, some stacked
accents). The masters themselves look right, but every style between them and their neighbours gets a
twisted shape: at weight 324, width 25, optical size 8 the stem of ї is a crooked wedge.

The start point of Regular (the default master) is taken as right. A contour counts as shifted when its
points fit those of Regular badly as they are and well after turning the start by some steps.

Some GRAD masters were made by adding a grade change to a master that already had the wrong start, so the
change landed on the wrong corners and the shape itself is off (the stem of ї leans by 15 units). For those,
the grade change is taken off again, corner by corner, and put on the right corners.

Run it before ukrainian.py, which builds the joined "її" from ї. Safe to run again: once fixed, nothing is
found. --check only reports.
"""
import argparse, math, os, plistlib, re
import xml.etree.ElementTree as ET

BAD, GOOD, GAIN = 0.05, 0.02, 0.2     # mean squared distance in a unit box: worse than BAD as is, better than GOOD turned, and under GAIN of before
GENERATED = {"yi_yi"}                 # written by ukrainian.py from ї; it follows when that script runs
CONTOUR = re.compile(r"(<contour>\r?\n)(.*?)([ \t]*</contour>)", re.S)
POINT = re.compile(r"[ \t]*<point\b[^>]*/>\r?\n")


def masters(designspace):
    root = os.path.dirname(designspace)
    files = [s.get("filename") for s in ET.parse(designspace).getroot().iter("source")]
    return [os.path.normpath(os.path.join(root, f)) for f in dict.fromkeys(files)]


def name(ufo): return os.path.basename(ufo).replace("RobotoFlex_", "").replace(".ufo", "")


def read(ufo):
    """glyph name -> (path, text, contours); a contour is a list of (x, y, type)."""
    d = os.path.join(ufo, "glyphs"); out = {}
    for n, f in plistlib.load(open(os.path.join(d, "contents.plist"), "rb")).items():
        path = os.path.join(d, f); text = open(path, encoding="utf-8", newline="").read()
        cons = [[(float(a["x"]), float(a["y"]), a.get("type", "")) for a in (dict(re.findall(r'(\w+)="([^"]*)"', p)) for p in POINT.findall(body))]
                for _, body, _ in CONTOUR.findall(text)]
        out[n] = (path, text, cons)
    return out


def unit(contour, shear):
    pts = [(x + y * shear, y) for x, y, _ in contour]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; w = max(xs) - min(xs) or 1; h = max(ys) - min(ys) or 1
    return [((x - min(xs)) / w, (y - min(ys)) / h) for x, y in pts]


def shift(ref, con, shear):
    """How many steps the start of con is ahead of ref, or 0."""
    n = len(ref)
    if n != len(con) or n < 3: return 0
    a, b = unit(ref, 0), unit(con, shear); ta, tb = [p[2] for p in ref], [p[2] for p in con]
    err = lambda r: sum((a[j][0] - b[(j + r) % n][0]) ** 2 + (a[j][1] - b[(j + r) % n][1]) ** 2 for j in range(n)) / n
    e0 = err(0)
    if e0 < BAD: return 0
    turns = [r for r in range(1, n) if all(ta[j] == tb[(j + r) % n] for j in range(n))]
    best = min(turns, key=err, default=0)
    return best if best and err(best) < GOOD and err(best) < e0 * GAIN else 0


def number(v): return f"{round(v, 4):g}"


def rewrite(text, index, r, values=None):
    """Turn the start of contour number index by r points; values, if given, are the new coordinates in the new order."""
    found = list(CONTOUR.finditer(text)); m = found[index]; lines = POINT.findall(m.group(2)); n = len(lines)
    new = [lines[(j + r) % n] for j in range(n)]
    if values:
        new = [re.sub(r'\by="[^"]*"', f'y="{number(y)}"', re.sub(r'\bx="[^"]*"', f'x="{number(x)}"', line, count=1), count=1) for line, (x, y) in zip(new, values)]
    return text[:m.start(2)] + "".join(new) + text[m.end(2):]


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("designspace"); p.add_argument("--check", action="store_true", help="only report")
    a = p.parse_args()
    ufos = masters(a.designspace); default = next(u for u in ufos if name(u) == "wght400")
    ref = {n: g[2] for n, g in read(default).items()}
    data, found = {}, {}                                  # master -> glyphs; (master, glyph, contour) -> shift
    for ufo in ufos:
        if ufo == default: continue
        m = name(ufo); slant = re.search(r"slnt(-?\d+)", m); shear = math.tan(math.radians(float(slant.group(1)))) if slant else 0
        data[m] = read(ufo)
        for n, (_, _, cons) in data[m].items():
            if n in GENERATED or n not in ref or len(ref[n]) != len(cons): continue
            for i, con in enumerate(cons):
                if r := shift(ref[n][i], con, shear): found[m, n, i] = r
    texts = {}
    for (m, n, i), r in sorted(found.items(), key=lambda kv: (kv[0][1], kv[0][0], kv[0][2])):
        path, text, cons = data[m][n]; con = cons[i]; size = len(con); values = None; note = ""
        base = re.sub(r"_GRAD-?\d+", "", m)
        if base != m and found.get((base, n, i)) == r:    # the grade change sits on the wrong corners: move it
            raw = data[base][n][2][i]
            values = [(raw[(j + r) % size][0] + con[j][0] - raw[j][0], raw[(j + r) % size][1] + con[j][1] - raw[j][1]) for j in range(size)]
            note = ", grade change moved to the right corners: " + " ".join(f"({number(x)},{number(y)})" for x, y in values)
        print(f"{n}: {m}, contour {i + 1}, start {r} point{'s' if r > 1 else ''} ahead{note}")
        texts[path] = rewrite(texts.get(path, text), i, r, values)
    if not a.check:
        for path, text in texts.items():
            with open(path, "w", encoding="utf-8", newline="") as f: f.write(text)
    print(f"{len(found)} contours in {len(texts)} files {'would change' if a.check else 'changed'}" if found else "all contours start at the same point in every master")


if __name__ == "__main__":
    main()
