"""Add a ROND (roundness) axis to a TrueType-curve designspace.

Reads sharp masters and writes a build-only copy in which every master has
a second drawing, layer "rond100", with its outer corners rounded.
ROND=0 is the original design, ROND=100 is fully round. The input is never modified.

    python tools/round_axis.py IN.designspace OUT_DIR [--text "abc"] [--jobs 6]

How a corner is handled: corner P becomes P1 (on) Q1 Q2 (off) P2 (on). At ROND=0 all
four sit on P, so the outline is unchanged. At ROND=100, P1 and P2 are moved
back along the outline and Q1, Q2 describe a circular arc between them. Which corners
are rounded is decided once, on the default master, so all masters stay compatible.
"""
import argparse, math, os
from concurrent.futures import ProcessPoolExecutor
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.ufoLib import UFOReader, UFOWriter
from fontTools.ufoLib.glifLib import GlyphSet

LAYER = "rond100"
CORNER = math.radians(35)      # smaller turns are treated as smooth
BEND = math.radians(60)        # a cut stops where the outline has bent this much
RADIUS = 0.55                  # largest corner radius, as a share of the stem
STEM_GLYPH = "l"


# --- geometry -------------------------------------------------------------
def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])

def turn(u, v):
    """Signed angle from u to v; positive = clockwise."""
    return -math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])

def seg_point(s, t):
    return lerp(s[0], s[1], t) if len(s) == 2 else lerp(lerp(s[0], s[1], t), lerp(s[1], s[2], t), t)

def seg_length(s, n=16):
    if len(s) == 2: return dist(*s)
    pts = [seg_point(s, i / n) for i in range(n + 1)]
    return sum(map(dist, pts, pts[1:]))

def seg_param(s, d, n=16):
    """Parameter at arc length d from the start of s."""
    if len(s) == 2:
        L = dist(*s); return min(1, d / L) if L else 0
    prev, run = s[0], 0
    for i in range(1, n + 1):
        p = seg_point(s, i / n); step = dist(prev, p)
        if step and run + step >= d: return (i - 1 + (d - run) / step) / n
        prev, run = p, run + step
    return 1

def seg_dir(s, end):
    """Tangent at the end (True) or start (False), skipping coincident points."""
    pts = s[::-1] if end else s
    for q in pts[1:]:
        if dist(pts[0], q) > 0.5: return sub(pts[0], q) if end else sub(q, pts[0])
    return None

def tangent(segs, i, end):
    """Direction arriving at the end of (or leaving the start of) segment i."""
    for k in range(len(segs)):
        v = seg_dir(segs[(i - k) % len(segs) if end else (i + k) % len(segs)], end)
        if v: return v
    return (1, 0)


# --- outlines -------------------------------------------------------------
def to_segments(points):
    """Closed point list [(xy, type)] -> [(on, on) | (on, off, on)], implied points explicit."""
    first = next((i for i, p in enumerate(points) if p[1]), None)
    if first is None: return None                       # all off-curve: nothing to round
    pts = points[first:] + points[:first + 1]
    segs, start, offs = [], pts[0][0], []
    for xy, typ in pts[1:]:
        if typ is None: offs.append(xy); continue
        for a, b in zip(offs, offs[1:]):
            mid = lerp(a, b, 0.5); segs.append((start, a, mid)); start = mid
        segs.append((start, offs[-1], xy) if offs else (start, xy))
        start, offs = xy, []
    return segs

def flatten(segs):
    return [seg_point(s, t / 8) for s in segs for t in range(8 if len(s) == 3 else 1)]

def covered(p, poly, tol=3):
    """True if p is inside poly or on its edge."""
    wn = 0
    for a, b in zip(poly, poly[1:] + poly[:1]):
        L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
        t = 0 if not L2 else max(0, min(1, ((p[0]-a[0])*(b[0]-a[0]) + (p[1]-a[1])*(b[1]-a[1])) / L2))
        if dist(p, lerp(a, b, t)) <= tol: return True
        side = (b[0]-a[0]) * (p[1]-a[1]) - (p[0]-a[0]) * (b[1]-a[1])
        if a[1] <= p[1] < b[1] and side > 0: wn += 1
        if b[1] <= p[1] < a[1] and side < 0: wn -= 1
    return wn != 0

def area(poly):
    return sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2

def find_corners(contours):
    """Per contour: (nodes to round, nodes a cut must not pass). Node i starts segment i."""
    polys = [flatten(c) if c else None for c in contours]
    areas = [area(q) if q else 0 for q in polys]
    # a hole lies inside a contour drawn in the opposite direction
    hole = [any(k != i and areas[k] * areas[i] < 0 and abs(areas[k]) > abs(areas[i]) and all(covered(p, polys[k]) for p in q[::4])
                for k in range(len(polys)) if polys[k]) if q else False for i, q in enumerate(polys)]
    out = []
    for ci, segs in enumerate(contours):
        if not segs: out.append(((), ())); continue
        keep, stop = [], []
        side = -1 if (areas[ci] > 0) != hole[ci] else 1     # some sources are drawn in reverse
        for i in range(len(segs)):
            a = side * turn(tangent(segs, i - 1, True), tangent(segs, i, False))
            p = segs[i][0]
            if abs(a) < CORNER or not seg_length(segs[i]): continue
            hidden = any(q and k != ci and not hole[k] and covered(p, q) for k, q in enumerate(polys))
            (keep if a > 0 and not hidden else stop).append(i)
        out.append((tuple(keep), tuple(stop)))
    return out

def round_contour(segs, keep, stop, radius):
    """Returns (sharp points, round points), structurally identical."""
    n = len(segs); L = [seg_length(s) for s in segs]
    theta = {i: min(max(abs(turn(tangent(segs, i - 1, True), tangent(segs, i, False))), 0.05), math.radians(150)) for i in keep}
    share = {i: math.tan(th / 2) for i, th in theta.items()}
    def walk(i, step):
        """Longest cut allowed from node i in one direction."""
        run, k = 0, i
        d0 = tangent(segs, i, False) if step > 0 else tangent(segs, i - 1, True)
        for _ in range(n):
            s = segs[k if step > 0 else k - 1]
            if len(s) == 3:                               # stop where the curve bends away
                q = s if step > 0 else s[::-1]; prev = q[0]; part = 0
                for u in range(1, 17):
                    pt = seg_point(q, u / 16); v = sub(pt, prev) if step > 0 else sub(prev, pt)
                    if dist(pt, prev) > 0.01 and abs(turn(d0, v)) > BEND: return max(run + part, 1)
                    part += dist(pt, prev); prev = pt
            run += seg_length(s); k = (k + step) % n
            if k in share:                                # shared edge: one circle touches both corners
                return run * share[i] / (share[i] + share[k])
            if k in stop: return run * 0.9
            v = tangent(segs, k, False) if step > 0 else tangent(segs, k - 1, True)
            if abs(turn(d0, v)) > BEND: return max(run, 1)
        return run / 2
    cut = {}
    for i, th in theta.items():
        r = min(radius, walk(i, -1) / share[i], walk(i, 1) / share[i])
        cut[i] = (r * share[i], th)
    new = list(segs); arcs = {}
    for i, (d, th) in cut.items():
        left, k = d, i                                    # forwards from the corner
        for _ in range(n):
            if L[k] > left or L[k] and k == (i - 1) % n: break
            left -= L[k]; k = (k + 1) % n
        s = new[k]; t = seg_param(segs[k], left)
        if len(s) == 3:                                   # keep the part after t
            full = segs[k]; p2 = seg_point(full, t); s = (p2, lerp(full[1], full[2], t), s[2])
        else: p2 = seg_point(segs[k], t); s = (p2, s[1])
        new[k] = s; j = i
        while j != k: new[j] = (p2,) * len(segs[j]); j = (j + 1) % n
        out_dir = seg_dir(s, False) or tangent(segs, k, False)
        arcs[i] = [None, p2, out_dir, th, k]
    trimmed = dict(enumerate(new))
    for i, (d, th) in cut.items():
        left, k = d, (i - 1) % n                          # backwards from the corner
        for _ in range(n):
            if L[k] > left or L[k] and k == i: break
            left -= L[k]; k = (k - 1) % n
        t = 1 - seg_param(tuple(reversed(segs[k])), left)
        full, cur = segs[k], trimmed[k]; p1 = seg_point(full, t)
        if len(full) == 3:
            # the start may already have been trimmed by the previous corner
            t0 = min((u / 64 for u in range(65)), key=lambda u: dist(seg_point(full, u), cur[0]))
            t0 = min(t0, t)
            ctrl = lerp(lerp(full[0], full[1], t), lerp(full[1], full[2], t), t0)
            cur = (cur[0], ctrl, p1)
        else: cur = (cur[0], p1)
        trimmed[k] = cur; j = (k + 1) % n
        while j != i: trimmed[j] = (p1,) * len(segs[j]); j = (j + 1) % n
        arcs[i][0] = p1; arcs[i].append(seg_dir(cur, True) or tangent(segs, k, True))
    sharp, soft = [], []
    for i in range(n):
        p = segs[i][0]; typ = "line" if len(segs[i - 1]) == 2 else "qcurve"
        if i in cut:
            p1, p2, d2, th, _, d1 = arcs[i]
            cross = d1[0] * d2[1] - d1[1] * d2[0]; x = p
            if abs(cross) > 1e-6 * (math.hypot(*d1) * math.hypot(*d2) + 1e-9):
                # where the two tangents meet: must lie ahead of p1 and behind p2
                u = ((p2[0]-p1[0]) * d2[1] - (p2[1]-p1[1]) * d2[0]) / cross
                v = ((p2[0]-p1[0]) * d1[1] - (p2[1]-p1[1]) * d1[0]) / cross
                c = (p1[0] + d1[0] * u, p1[1] + d1[1] * u)
                if u > 0 and v < 0 and max(dist(c, p1), dist(c, p2)) < 3 * cut[i][0] + 1: x = c
            th = min(max(abs(turn(d1, d2)), 0.05), math.radians(170))
            f = math.tan(th / 4) / math.tan(th / 2)
            soft += [(p1, typ), (lerp(p1, x, f), None), (lerp(p2, x, f), None), (p2, "qcurve")]
            sharp += [(p, typ), (p, None), (p, None), (p, "qcurve")]
        else:
            soft.append((trimmed[i][0], typ)); sharp.append((p, typ))
        if len(segs[i]) == 3:
            soft.append((trimmed[i][1], None)); sharp.append((segs[i][1], None))
    return sharp, soft


# --- UFO reading and writing ----------------------------------------------
class Glyph: pass

def read(gs, name):
    g, pen = Glyph(), RecordingPointPen()
    gs.readGlyph(name, g, pen); contours, comps = [], []
    for op, args, kw in pen.value:
        if op == "beginPath": contours.append([])
        elif op == "addPoint": contours[-1].append((tuple(args[0]), args[1]))
        elif op == "addComponent": comps.append((args, kw))
    return g, contours, comps

def draw(contours, comps):
    def f(pen):
        for c in contours:
            pen.beginPath()
            for (x, y), typ in c: pen.addPoint((round(x, 2), round(y, 2)), segmentType=typ)
            pen.endPath()
        for args, kw in comps: pen.addComponent(*args, **kw)
    return f

def plan(ufo, names):
    gs = GlyphSet(ufo + "/glyphs"); out = {}
    for n in names or gs.keys():
        segs = [to_segments(c) for c in read(gs, n)[1]]
        if segs: out[n] = find_corners(segs)
    return out

def stem(gs):
    c = read(gs, STEM_GLYPH)[1][0]
    return abs(c[-1][0][0] - c[0][0][0])

def build_master(job):
    src, dst, corners, names = job
    gs = GlyphSet(src + "/glyphs"); radius = stem(gs) * RADIUS
    r, w = UFOReader(src), UFOWriter(dst, formatVersion=3)
    info = Glyph(); r.readInfo(info); w.writeInfo(info)
    w.writeGroups(r.readGroups()); w.writeKerning(r.readKerning()); w.writeLib(r.readLib())
    base = w.getGlyphSet(); soft = w.getGlyphSet(LAYER, defaultLayer=False)
    wanted = set(names or gs.keys())                       # unchanged files are left alone
    for n in set(base.keys()) - wanted: base.deleteGlyph(n)
    for n in set(soft.keys()) - {n for n in wanted if any(k for k, _ in corners.get(n, ()))}: soft.deleteGlyph(n)
    for n in sorted(wanted):
        g, contours, comps = read(gs, n)
        if not any(k for k, _ in corners.get(n, ())):
            base.writeGlyph(n, g, draw(contours, comps)); continue
        a, b = [], []
        for c, (keep, stop) in zip(contours, corners[n]):
            s, q = round_contour(to_segments(c), keep, stop, radius) if keep else (c, c)
            a.append(s); b.append(q)
        base.writeGlyph(n, g, draw(a, comps)); soft.writeGlyph(n, g, draw(b, comps))
    base.writeContents(); soft.writeContents()
    w.writeLayerContents(["public.default", LAYER]); w.close()
    return dst

def closure(ufo, text):
    """Glyphs needed for text, including components."""
    gs = GlyphSet(ufo + "/glyphs"); chars = {u: n for n, us in gs.getUnicodes().items() for u in us}
    todo, seen = [".notdef", "space", STEM_GLYPH] + [chars[ord(c)] for c in text if ord(c) in chars], set()
    while todo:
        n = todo.pop()
        if n in seen: continue
        seen.add(n); todo += [a[0] for a, _ in read(gs, n)[2]]
    return sorted(seen)

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("designspace"); ap.add_argument("out")
    ap.add_argument("--text", help="only these characters, for quick tests")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    ds = DesignSpaceDocument.fromfile(a.designspace); root = os.path.dirname(os.path.abspath(a.designspace))
    default = os.path.join(root, ds.findDefault().filename)
    names = closure(default, a.text) if a.text else None
    corners = plan(default, names)
    print(f"{sum(len(k) for g in corners.values() for k, _ in g)} corners in {len(corners)} drawn glyphs")
    os.makedirs(a.out, exist_ok=True); jobs = []
    for s in list(ds.sources):
        name = os.path.basename(s.filename)
        jobs.append((os.path.join(root, s.filename), os.path.join(a.out, name), corners, names))
        s.filename, s.path = name, None
        r = SourceDescriptor(filename=name, layerName=LAYER, name=f"{s.name or name} round", location={**s.location, "ROND": 100})
        s.location = {**s.location, "ROND": 0}; ds.addSource(r)
    ds.addAxis(AxisDescriptor(tag="ROND", name="ROND", minimum=0, default=0, maximum=100, labelNames={"en": "Roundness"}))
    for i in ds.instances: i.location = {**i.location, "ROND": 0}
    if names: ds.rules, ds.instances = [], []
    with ProcessPoolExecutor(a.jobs) as pool:
        for k, _ in enumerate(pool.map(build_master, jobs), 1):
            if k % 10 == 0 or k == len(jobs): print(f"{k}/{len(jobs)} masters", flush=True)
    if not names:                                          # shared feature code
        fea = os.path.join(root, "1A-drawings", "features", "RobotoFlex.fea")
        with open(fea, encoding="utf-8") as f, open(os.path.join(a.out, os.path.basename(ds.findDefault().filename), "features.fea"), "w", encoding="utf-8", newline="\n") as o: o.write(f.read())
    ds.write(os.path.join(a.out, "Round.designspace"))

if __name__ == "__main__":
    main()
