"""Ukrainian spacing and stress marks for the sharp masters. Edits the sources in place.

    python tools/ukrainian.py robo-round/sources/RoboRound.designspace [--check]

1. Kerning around ї and Ї. Without it the four dots of "її" are evenly spaced and the
   word is hard to read. The gap to the next letter becomes the gap inside ї plus SHARE
   of a dot (SHARE_HEAVY in heavy masters), measured in every master. Letters without dots
   only have to stay clear (CLEAR).
2. Dots of ї and Ї. In heavy masters they were squeezed into tall ovals to fit the narrow
   letter. They become nearly round and may hang over the sides, as in Fixel, and keep a gap
   between them (DOT_GAP). Masters where they are already good are left alone, and so are
   masters without kerning: nothing could keep their wider dots clear of the next letter.
3. The joined "її" (glyph yi_yi): two stems, two dots and between them the inner dots merged
   into one wide shape. It is built from ї, spaced like ії and
   kerned like ї. The feature file uses it by default; stylistic set 1 brings back four dots.
4. "top" anchors on the vowels, so a stress mark (U+0301) sits over its letter.

Safe to run again: it replaces its own values. That also overwrites hand edits to the
kerning pairs, anchors and heavy dots listed below. --check only reports what would change.
"""
import argparse, math, os, plistlib, re
import xml.etree.ElementTree as ET

SHARE = 0.35            # extra gap between neighbouring dots, as a share of the dot width
SHARE_HEAVY = 0.2       # the same where the dots hang over the sides, or "її" gets a hole between the stems
# neighbours that have ink at the height of the dots and really occur next to ї
LOWER = "yi iukran ishort".split()
MARKS = "quoteright quotesingle quotedbl quoteleft quotedblleft quotedblright apostrophemod".split()
UPPER = "Yi Iukran Ishort".split()
# every other neighbour only has to stay clear of the dots
OTHER_LOWER = "acyr be ve ghe gheup de ie ieukran zhe ze icyr ka el em en ocyr pe er es te ucyr ef ha tse che sha shcha soft yu ya".split()
OTHER_UPPER = "Acyr Be Ve Ghe Gheup De Ie Ieukran Zhe Ze Icyr Ka El Em En Ocyr Pe Er Es Te Ucyr Ef Ha Tse Che Sha Shcha Soft Yu Ya".split()
OTHER_MARKS = "parenleft parenright exclam question guillemotleft guillemotright".split()
MARK = 0.6             # an apostrophe or quote may come this much nearer to the dots than another dot
CLEAR = 0.2            # that distance, as a share of the dot width
# (master, neighbour) -> extra room. This in-between master also shapes the condensed display styles, which have
# no master of that weight: "ї!" gets too tight there without it.
ROOM = {("opsz144_wght700", "exclam"): 45}
# vowel -> Latin glyph whose anchor it copies (None: centre of the outline)
VOWELS = {"acyr": "a", "ie": "e", "ieukran": None, "icyr": None, "ocyr": "o", "ucyr": "y", "yu": None, "ya": None,
          "yeru": None, "ecyr": None, "yi": None, "io": None,
          "Acyr": "A", "Ie": "E", "Ieukran": None, "Icyr": None, "Iukran": "I", "Yi": None, "Ocyr": "O", "Ucyr": None,
          "Yu": None, "Ya": None, "Yeru": None, "Ecyr": None, "Io": None}
DOTTED = {"yi", "io", "Yi", "Io"}
DOT_RATIO = 0.97        # width of a corrected dot, as a share of its height (Fixel Bold and Black)
OVAL = 0.9              # dots narrower than this share of their height get corrected
DOT_GAP = 0.13          # smallest gap between the dots, as a share of the letter's width (Fixel ExtraBold has more)
CROWDED = 0.5           # dots wider than this share of the letter need that gap checked
MERGED = 1.6            # width of the merged middle of the joined "її", as a share of a dot
OVERHANG = 0.13         # how far a corrected dot may hang over each side, as a share of the letter's width
SLANT = math.tan(math.radians(10))
DOT_TUCK = 85           # a stress mark over dots sits this much closer than over a plain letter


class Master:
    def __init__(self, ufo):
        self.ufo, self.dir, self.cache = ufo, os.path.join(ufo, "glyphs"), {}
        with open(os.path.join(self.dir, "contents.plist"), "rb") as f: self.files = plistlib.load(f)

    def __contains__(self, n): return n in self.files

    def glyph(self, n):
        if n not in self.cache:
            r = ET.parse(os.path.join(self.dir, self.files[n])).getroot(); adv = r.find("advance"); cs, comps = [], []
            for e in r.find("outline") if r.find("outline") is not None else []:
                if e.tag == "contour": cs.append([(float(p.get("x")), float(p.get("y")), p.get("type")) for p in e.findall("point")])
                else: comps.append((e.get("base"), float(e.get("xOffset", 0)), float(e.get("yOffset", 0))))
            self.cache[n] = (float(adv.get("width", 0)) if adv is not None else 0, cs, comps,
                             {a.get("name"): (float(a.get("x")), float(a.get("y"))) for a in r.findall("anchor")})
        return self.cache[n]

    def contours(self, n):
        out = list(self.glyph(n)[1])
        for base, dx, dy in self.glyph(n)[2]: out += [[(x + dx, y + dy, t) for x, y, t in c] for c in self.contours(base)]
        return out

    def box(self, n):
        p = [q for c in self.contours(n) for q in c]
        return min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)


def polygon(contour, steps=6):
    """Closed outline as straight pieces (quadratic curves, implied points included)."""
    start = next((i for i, p in enumerate(contour) if p[2]), 0)
    pts = contour[start:] + contour[:start + 1]; out, offs = [pts[0][:2]], []
    for x, y, typ in pts[1:]:
        if typ is None: offs.append((x, y)); continue
        for k, c in enumerate(offs):
            a = out[-1]; e = (x, y) if k == len(offs) - 1 else ((c[0] + offs[k + 1][0]) / 2, (c[1] + offs[k + 1][1]) / 2)
            out += [tuple((1-t)**2 * a[i] + 2*t*(1-t) * c[i] + t*t * e[i] for i in (0, 1)) for t in (j / steps for j in range(1, steps + 1))]
        if not offs: out.append((x, y))
        offs = []
    return out

def profile(m, n, rows):
    """Leftmost and rightmost ink on each row."""
    lo, hi = {}, {}
    for c in m.contours(n):
        p = polygon(c)
        for a, b in zip(p, p[1:]):
            for y in rows:
                if min(a[1], b[1]) <= y <= max(a[1], b[1]) and a[1] != b[1]:
                    x = a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
                    lo[y] = min(lo.get(y, x), x); hi[y] = max(hi.get(y, x), x)
    return lo, hi

def dots(m, n):
    """The two dots of a dieresis letter, left to right, as boxes."""
    boxes = [(min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c)) for c in m.contours(n)]
    top = sorted(sorted(boxes, key=lambda b: -b[1])[:2]); assert len(top) == 2, (m.ufo, n)
    return top

def round_dots(m, n, check):
    """Correct oval dots. Returns (old size, new size, overhang) or None."""
    adv, cs, _, _ = m.glyph(n); lean = SLANT if "slnt-10" in m.ufo else 0
    box = lambda c: (min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c))
    # upright copies of the two highest contours
    top = sorted(sorted(range(len(cs)), key=lambda i: -box(cs[i])[1])[:2], key=lambda i: box(cs[i])[0])
    up = [box([(x - lean * y, y) for x, y, _ in cs[i]]) for i in top]
    w0, h0 = up[0][2] - up[0][0], up[0][3] - up[0][1]
    if w0 / h0 >= OVAL and (n != "yi" or w0 < CROWDED * adv or not os.path.exists(os.path.join(m.ufo, "kerning.plist")) or up[1][0] - up[0][2] >= DOT_GAP * adv - 2): return None
    if w0 / h0 >= OVAL: w, h = w0, h0   # the shape is fine, only the gap is too small
    elif n == "yi":                       # smaller than the dot of і, more so the wider that dot is (measured in Fixel)
        i = max(m.contours("iukran"), key=lambda c: box(c)[1]); i = box([(x - lean * y, y) for x, y, _ in i]); wi = i[2] - i[0]
        w = wi * min(0.93, max(0.6, 0.92 - 0.5 * (wi / adv - 0.4))); h = w / DOT_RATIO
    else: h = h0; w = h * DOT_RATIO
    gap = max(up[1][0] - up[0][2], DOT_GAP * adv)
    if 2 * w + gap > adv * (1 + 2 * OVERHANG): w = (adv * (1 + 2 * OVERHANG) - gap) / 2; h = w / DOT_RATIO
    mid = (up[0][0] + up[1][2]) / 2
    path = os.path.join(m.dir, m.files[n])
    with open(path, encoding="utf-8", newline="") as f: text = f.read()
    parts = re.split(r"(<contour>.*?</contour>)", text, flags=re.S)
    for i, b, side in zip(top, up, (-1, 1)):
        cx, cy, nx = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, mid + side * (gap + w) / 2; k = 2 * i + 1
        pts = []
        for x, y, typ in cs[i]:
            y1 = cy + (y - cy) * h / (b[3] - b[1]); x1 = nx + (x - lean * y - cx) * w / (b[2] - b[0]) + lean * y1
            pts.append((round(x1), round(y1), typ))
        new = iter(pts)
        def move(_): x, y, _t = next(new); return f'<point x="{x}" y="{y}"'
        parts[k] = re.sub(r'<point x="[^"]*" y="[^"]*"', move, parts[k]); cs[i][:] = pts
        if next(new, None): raise SystemExit(f"{path}: could not rewrite the dots")
    if not check:
        with open(path, "w", encoding="utf-8", newline="") as f: f.write("".join(parts))
    return (round(w0), round(h0)), (round(w), round(h)), round(w + gap / 2 - adv / 2)

def widen(dot, extra, where):
    """A dot pulled apart in the middle: the same round ends, joined by straight lines."""
    on = [i for i, p in enumerate(dot) if p[2]]
    if len(on) != 4 or on[0] != 0 or not dot[0][0] < dot[on[2]][0] or not dot[on[1]][1] > dot[on[3]][1]: raise SystemExit(f"{where}: unexpected dot outline")
    top, right, bottom = on[1:]; out = []
    for i, (x, y, typ) in enumerate(dot):
        if i in (top, bottom):                             # one point becomes the two ends of a straight line
            sides = (-1, 1) if i == top else (1, -1)
            out += [(x + sides[0] * extra / 2, y, typ), (x + sides[1] * extra / 2, y, "line")]
        else: out.append((x + (extra / 2 if top < i < bottom else -extra / 2), y, typ))
    return out

def join(m, check):
    """Write yi_yi: both stems of "її", with the two inner dots merged. Returns True if a file changes."""
    adv, cs, _, _ = m.glyph("yi"); low = lambda c: min(p[1] for p in c); mid = lambda c: (min(p[0] for p in c) + max(p[0] for p in c)) / 2
    order = sorted(range(len(cs)), key=lambda i: low(cs[i])); assert len(order) == 3, m.ufo
    stem = cs[order[0]]; left, right = sorted((cs[i] for i in order[1:]), key=mid)
    half = (adv + mid(right) - mid(left)) / 2
    wide = lambda c: max(p[0] for p in c) - min(p[0] for p in c); w = wide(left)
    inner = mid(right) - mid(left) - (w + wide(right)) / 2     # never closer to the outer dots than the dots of ї are
    extra = max(0, min((MERGED - 1) * w, 2 * (half - w - inner)))
    parts = [(left, 0), (stem, 0), (widen(left, extra, m.ufo), half), (stem, adv), (right, adv)]
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<glyph name="yi_yi" format="2">', f'\t<advance width="{2 * adv:g}"/>', "\t<outline>"]
    path = os.path.join(m.dir, m.files["yi"])
    for c, dx in parts:
        curved = c is not stem
        out.append("\t\t<contour>")
        for x, y, typ in c:
            extra = (f' type="{typ}"' if typ else "") + (' smooth="yes"' if typ and curved else "")
            out.append(f'\t\t\t<point x="{round(x + dx)}" y="{round(y)}"{extra}/>')
        out.append("\t\t</contour>")
    text = "\n".join(out + ["\t</outline>", "</glyph>", ""]); changed = False
    def save(path, new):
        nonlocal changed
        old = None
        if os.path.exists(path):
            with open(path, encoding="utf-8", newline="") as f: old = f.read()
        if old == new: return
        changed = True
        if not check:
            with open(path, "w", encoding="utf-8", newline="") as f: f.write(new)
    save(os.path.join(m.dir, "yi_yi.glif"), text)
    if "yi_yi" not in m.files:                             # register it right after yi, leaving the rest as is
        for path, pattern, line in ((os.path.join(m.dir, "contents.plist"), r"([ \t]*)<key>yi</key>(\r?\n)[ \t]*<string>[^<]*</string>\r?\n", r"\g<0>\1<key>yi_yi</key>\2\1<string>yi_yi.glif</string>\2"),
                                    (os.path.join(m.ufo, "lib.plist"), r"(<key>public\.glyphOrder</key>\s*<array>.*?)([ \t]*)<string>yi</string>(\r?\n)", r"\g<0>\2<string>yi_yi</string>\3")):
            with open(path, encoding="utf-8", newline="") as f: old = f.read()
            new, n = re.subn(pattern, line, old, count=1, flags=re.S)
            if n != 1: raise SystemExit(f"{path}: could not register yi_yi")
            plistlib.loads(new.encode("utf-8")); save(path, new)
    return changed

def kerns(m, exists):
    out = {}
    loose = OTHER_LOWER + OTHER_UPPER + OTHER_MARKS
    for yi, others in (("yi", LOWER + MARKS + UPPER + loose), ("Yi", UPPER + MARKS + LOWER + loose)):
        a, b = dots(m, yi); dot = b[2] - b[0]; inner = b[0] - a[2]
        y0, y1 = min(a[1], b[1]), max(a[3], b[3]); rows = [y0 + (y1 - y0) * k / 16 for k in range(-2, 19)]
        adv = m.glyph(yi)[0]; mine = profile(m, yi, rows)
        want = inner + (SHARE_HEAVY if b[2] - a[0] > adv and "slnt-10" not in m.ufo or b[2] - a[0] > adv + 40 else SHARE) * dot
        for o in others:
            if o not in exists: continue
            other, w = profile(m, o, rows), m.glyph(o)[0]
            for left, right, L, R, aw in ((yi, o, mine, other, adv), (o, yi, other, mine, w)):
                # compare rows a little apart too, so round shapes do not touch diagonally
                gaps = [aw - L[1][p] + R[0][q] for i, p in enumerate(rows) for q in rows[max(0, i - 2):i + 3] if p in L[1] and q in R[0]]
                clear = max(90 if "opsz144" in m.ufo and "wdth25" in m.ufo else 55 if "opsz144" in m.ufo else 40, CLEAR * dot) + ROOM.get((os.path.basename(m.ufo)[11:-4], o), 0)
                need = max(MARK * want, clear) if o in MARKS else want if o[0].isupper() == yi[0].isupper() and o not in loose else clear
                # a pair of two ї is measured at the height of both kinds of dots; keep the larger need
                out[left, right] = max(out.get((left, right), 0), round(need - min(gaps)) if gaps else 0)
    return out

def accents(m, d):
    """Anchor position per vowel; d is the default master, which has all Latin anchors."""
    flat = lambda n: m.box(n)[3]
    out = {}
    for n, latin in VOWELS.items():
        upper = n[0].isupper(); ref = "Icyr" if upper else "icyr"; base = "A" if upper else "a"
        l, _, r, top = m.box(n)
        if latin and "top" in m.glyph(latin)[3]: x = m.glyph(latin)[3]["top"][0]
        elif latin:                                       # no anchors in this master: keep the default proportion
            dl, _, dr, _ = d.box(latin); x = l + (d.glyph(latin)[3]["top"][0] - dl) / (dr - dl) * (r - l)
        elif n in DOTTED:
            a, b = dots(m, n); x = (a[0] + b[2]) / 2
        else: x = (l + r) / 2
        # height as for Latin; where Latin has no anchor, follow the flat letter height
        y = m.glyph(base)[3]["top"][1] if "top" in m.glyph(base)[3] else d.glyph(base)[3]["top"][1] + flat(ref) - d.box(ref)[3]
        if n in DOTTED: y = max(p[3] for p in dots(m, n)) - DOT_TUCK
        out[n] = (round(x), round(y))
    return out

def write_anchor(m, n, xy, check):
    path = os.path.join(m.dir, m.files[n])
    with open(path, encoding="utf-8", newline="") as f: old = f.read()
    nl = "\r\n" if "\r\n" in old else "\n"
    new = re.sub(r'[ \t]*<anchor name="top"[^>]*/>\r?\n', "", old)
    new = new.replace("</glyph>", f'\t<anchor name="top" x="{xy[0]}" y="{xy[1]}"/>{nl}</glyph>', 1)
    if new != old and not check:
        with open(path, "w", encoding="utf-8", newline="") as f: f.write(new)
    return new != old

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("designspace"); ap.add_argument("--check", action="store_true", help="report only")
    a = ap.parse_args(); root = os.path.dirname(os.path.abspath(a.designspace))
    ds = ET.parse(a.designspace).getroot(); ufos = list(dict.fromkeys(s.get("filename") for s in ds.iter("source")))
    masters = [Master(os.path.join(root, u)) for u in ufos]
    default = next(m for m in masters if m.ufo.endswith("RobotoFlex_wght400.ufo"))
    kerned = [m for m in masters if os.path.exists(os.path.join(m.ufo, "kerning.plist"))]
    exists = set.intersection(*(set(m.files) for m in kerned))
    dotted = {(os.path.basename(m.ufo)[11:-4], n): d for m in masters for n in ("yi", "Yi") if (d := round_dots(m, n, a.check))}
    joined = sum(join(m, a.check) for m in masters)
    table = {m.ufo: kerns(m, exists) for m in kerned}
    with open(os.path.join(default.ufo, "kerning.plist"), "rb") as f: before = plistlib.load(f)
    # pairs written by an earlier run are kept up to date even if they are now small
    pairs = [p for p in table[default.ufo] if max(t[p] for t in table.values()) >= 10 or p[1] in before.get(p[0], {})]
    changed = 0
    for m in kerned:                                       # every kerned master gets every pair, zero included
        path = os.path.join(m.ufo, "kerning.plist")
        with open(path, "rb") as f: k = plistlib.load(f)
        new = {l: dict(r) for l, r in k.items()}
        for l, r in pairs: new.setdefault(l, {})[r] = table[m.ufo][l, r]
        new["yi_yi"] = dict(new["yi"])                     # its ends are the ends of ї
        for row in new.values():
            if "yi" in row: row["yi_yi"] = row["yi"]
        if new != k:
            changed += 1
            if not a.check:
                with open(path, "wb") as f: plistlib.dump(new, f, sort_keys=True)
    marks = sum(write_anchor(m, n, xy, a.check) for m in masters for n, xy in accents(m, default).items())
    print(f"{len(pairs)} pairs; {changed} kerning files and {marks} glyph files {'would change' if a.check else 'changed'}")
    if joined: print(f"joined її {'to write' if a.check else 'written'} in {joined} masters")
    if dotted: print(f"dots {'to correct' if a.check else 'corrected'} in {len(dotted)} glyphs: (old size) (new size) overhang per side")
    for (name, n), d in dotted.items(): print(f"  {name:38}{n}  {d[0]} {d[1]} {d[2]}")
    print("Regular:", {p: v for p in pairs if (v := table[default.ufo][p])})
    print("yi+yi range:", min(t["yi", "yi"] for t in table.values()), "to", max(t["yi", "yi"] for t in table.values()))

if __name__ == "__main__":
    main()
