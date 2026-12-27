"""Add a ROND (roundness) axis to a TrueType-curve designspace.

Reads sharp masters and writes a build-only copy in which every master has
a second drawing, layer "rond100", with its outer corners rounded.
ROND=0 is the original design, ROND=100 is fully round. The input is never modified.

    python tools/round_axis.py IN.designspace OUT_DIR [--text "abc"] [--jobs 6]

How a corner is handled: corner P becomes P1 (on) Q1 Q2 ... (off) P2 (on). At ROND=0 all
of them sit on P, so the outline is unchanged. At ROND=100, P1 and P2 are moved
back along the outline and the Q points describe a circular arc between them. A sharp corner,
as at the end of a diagonal, gets more Q points than a right angle, or the arc would be lumpy.
Which corners are rounded, and with how many points, is decided once, on the default master,
so all masters stay compatible.

Rounding alone makes a letter look smaller and its thin strokes weaker, so the round version is also redrawn:
- Bars. In letters and digits, thin horizontal strokes get thicker until the bars of B are BAR of its stem, as far as the counters
  allow (COUNTER). Each master takes a share of the difference between the default master and the thickest
  master of the thin-stroke axis (BAR_AXIS), so every glyph follows the way its designers drew it.
  The waist of B-like letters is then raised to MIDDLE of their outer bars, while the counters are
  tall enough to give the room (WAIST).
- Stroke ends. A round end that stands on a line of the text (the foot or top of a stem or leg, the foot
  of "a") touches the line in one point and looks short. It moves out by END_AREA of its radius, which
  gives it the area of the flat end, and by at most OVERSHOOT of the overshoot of "o", as in Nunito and
  Varela Round. It moves straight out from its cut, so a slanted leg does not come nearer to the next
  letter. Ends that point sideways (arms, hooks, crossbars, terminals of "c", "r", "f", the foot of "Л")
  stay as they are: they lose no height, and moving them would change the spacing.
  An end that faces a dot ("i", "j", "!") takes at most END_GAP of the gap between them.
- Upper arms of K and Zhe. They are thinner than the legs, which a flat cut hides and a round end shows.
- Dots. The original ones are slightly square; they become true ovals of the same size (circles where
  width and height are equal), and the merged middle of "її" gets half ovals as ends.
"""
import copy
import argparse, math, os, unicodedata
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
ARM = 0.94                     # thickness of the upper arms of K and Zhe, as a share of the stem
ARMS = {f + x for f in ("K", "k", "Ka", "ka", "Zhe", "zhe") for x in ("", ".bgr", "descender", "bashkircyr", "verticalstrokecyr")} | {"kappa"}
DOT = 1.7                      # round shapes lower than this many stems are dots
ARC = math.radians(32)         # largest turn drawn with one curve
BAR = 0.83                     # bars of B in the round drawing, as a share of its stem
COUNTER = 0.15                 # ... but a counter loses at most this share of its height
MIDDLE = 0.9                   # waist of B-like letters, as a share of their outer bars
WAIST = 0.10                   # ... for which a counter may lose this share more, if it is taller than the stem;
WAIST_NONE = 0.5               # a counter lower than this many stems gives nothing (Black at display size)
BAR_GLYPH, BAR_AXIS = "B", "YOPQ"
OVERSHOOT = 0.8                # round stroke ends pass the line by this share of the overshoot of "o"
END_AREA = 0.215               # ... and by at most this share of their radius, which keeps the area of a flat end
END_TURN = (math.radians(145), math.radians(215))   # the two corners of a stroke end turn this much together,
END_ROUND = 0.75               # their curves take at least this share of the cut between them,
END_SIDE = 0.6                 # and the stroke runs back at least this many cuts on both sides
END_GAP = 0.1                  # an end that faces a dot ("i", "!") takes at most this share of the gap,
END_NEAR = 4                   # when the dot is nearer than this many stroke widths
QUOTES = "quoteright quoteleft quotedblright quotedblleft apostrophemod".split()
QUOTE = 0.72             # size of the apostrophe and curly quotes in heavy masters, as a share of the drawn size
QUOTE_FROM, QUOTE_FULL = 0.091, 0.163     # stem as a share of the em: Regular (full size) and weight 800 (QUOTE)
UPM = 2048
BAR_KINDS = ("Lu", "Ll", "Lo", "Nd", "No")   # thicker bars are for letters and digits, not punctuation, symbols or accents
SLANT = math.tan(math.radians(10))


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
    """Per contour: (nodes to round, nodes a cut must not pass, curves per rounded node). Node i starts segment i."""
    polys = [flatten(c) if c else None for c in contours]
    areas = [area(q) if q else 0 for q in polys]
    # a hole lies inside a contour drawn in the opposite direction
    hole = [any(k != i and areas[k] * areas[i] < 0 and abs(areas[k]) > abs(areas[i]) and all(covered(p, polys[k]) for p in q[::4])
                for k in range(len(polys)) if polys[k]) if q else False for i, q in enumerate(polys)]
    out = []
    for ci, segs in enumerate(contours):
        if not segs: out.append(((), (), ())); continue
        keep, stop, parts = [], [], []
        side = -1 if (areas[ci] > 0) != hole[ci] else 1     # some sources are drawn in reverse
        for i in range(len(segs)):
            a = side * turn(tangent(segs, i - 1, True), tangent(segs, i, False))
            p = segs[i][0]
            if abs(a) < CORNER or not seg_length(segs[i]): continue
            hidden = any(q and k != ci and not hole[k] and covered(p, q) for k, q in enumerate(polys))
            if a > 0 and not hidden: keep.append(i); parts.append(max(2, math.ceil(a / ARC - 0.05)))
            else: stop.append(i)
        out.append((tuple(keep), tuple(stop), tuple(parts)))
    return out

def arc(p1, x, p2, th, n):
    """Off-curve points of n curves for an arc that turns by th from p1 to p2; the tangents meet at x."""
    h = math.tan(th / 2); out = []
    for k in range(n):
        phi = (k + 0.5) * th / n; r = 1 / math.cos(th / 2 / n); u, v = r * math.cos(phi) - 1, r * math.sin(phi)
        c = u / (math.cos(th) - 1); b = (v - c * math.sin(th)) / h            # on a unit circle: q = p1 + b (x - p1) + c (p2 - p1)
        out.append(tuple(p1[i] + b * (x[i] - p1[i]) + c * (p2[i] - p1[i]) for i in (0, 1)))
    return out

def find_arms(segs, keep):
    """Upper ends of diagonals: nodes i where the edge i -> i+1 is the flat cut."""
    out = []; n = len(segs); middle = (min(s[0][1] for s in segs) + max(s[0][1] for s in segs)) / 2
    for i in keep:
        a, b = segs[i][0], segs[(i + 1) % n][0]
        if (i + 1) % n not in keep or abs(a[1] - b[1]) > 5 or a[1] < middle: continue
        turns = [abs(turn(tangent(segs, k - 1, True), tangent(segs, k, False))) for k in (i, (i + 1) % n)]
        if abs(sum(turns) - math.pi) < 0.15 and abs(turns[0] - turns[1]) > 0.5: out.append(i)
    return tuple(out)

def meet(a, u, b, v):
    """Where the line through a along u meets the line through b along v."""
    cross = u[0] * v[1] - u[1] * v[0]
    if abs(cross) < 1e-3 * math.hypot(*u) * math.hypot(*v): return None
    k = ((b[0] - a[0]) * v[1] - (b[1] - a[1]) * v[0]) / cross
    return a[0] + u[0] * k, a[1] + u[1] * k

def thicken(segs, arms, target):
    """Move both sides of each arm apart until it is target thick. Straight outlines only."""
    p = [s[0] for s in segs]; n = len(p)
    for i in arms:
        a, b, a2, b2, a3, b3 = (p[(i + k) % n] for k in (0, 1, -1, 2, -2, 3))
        u, v = sub(a2, a), sub(b2, b); cut = b[0] - a[0]
        thick = abs(cut) * (abs(u[1]) / math.hypot(*u) + abs(v[1]) / math.hypot(*v)) / 2
        if thick >= target: continue
        move = cut * (target / thick - 1) / 2
        na, nb = (a[0] - move, a[1]), (b[0] + move, b[1])
        ends = meet(na, u, a2, sub(a3, a2)), meet(nb, v, b2, sub(b3, b2))
        for k, q, old in ((-1, ends[0], a2), (2, ends[1], b2)):
            if q is None or dist(q, old) > 6 * abs(move) + 1: raise SystemExit("an arm of K or Zhe has an unexpected outline")
            p[(i + k) % n] = q
        p[i], p[(i + 1) % n] = na, nb
    return [(p[i], p[(i + 1) % n]) for i in range(n)]

def is_dot(contours, ci, stem):
    """A small solid shape made of four quarter curves, perhaps with straight pieces between them."""
    c = contours[ci]; curves = [s for s in c if len(s) == 3]
    ys = [s[0][1] for s in c]; xs = [s[0][0] for s in c]
    if len(curves) != 8 or len(c) not in (8, 10) or max(ys) - min(ys) > DOT * stem or max(xs) - min(xs) > 2 * DOT * stem: return False
    poly = flatten(c)
    return not any(covered(o[0][0], poly) for k, o in enumerate(contours) if k != ci and o)

def round_dot(points):
    """The same dot as a true oval, or as a bar with half ovals as ends."""
    on = [i for i, q in enumerate(points) if q[1]]; P = [points[i][0] for i in on]
    y0, y1 = min(q[1] for q in P), max(q[1] for q in P); h = y1 - y0
    mean = lambda v: sum(v) / len(v)
    lean = (mean([q[0] for q in P if q[1] > y1 - .1 * h]) - mean([q[0] for q in P if q[1] < y0 + .1 * h])) / h
    up = [(q[0] - lean * q[1], q[1]) for q in P]; x0, x1 = min(q[0] for q in up), max(q[0] for q in up)
    tops = [q[0] for q in up if q[1] > y1 - .1 * h]; flat = max(tops) - min(tops)
    w = x1 - x0 - flat; rx, ry = w / 2, h / 2             # same width and height: a period stays on the baseline
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; new = {}
    for i, q in zip(on, up):
        if q[1] > y1 - .1 * h or q[1] < y0 + .1 * h:
            side = 0 if not flat else math.copysign(flat / 2, q[0] - cx); new[i] = (cx + side, cy + math.copysign(ry, q[1] - cy)), "v"
        else: new[i] = (cx + math.copysign(flat / 2 + rx, q[0] - cx), cy), "h"
    out = []; f = math.tan(math.pi / 8)
    for i, (_, typ) in enumerate(points):
        if typ: q = new[i][0]
        else:
            a = next(k for k in range(i, i - 3, -1) if k % len(points) in new) % len(points); b = next(k for k in range(i, i + 3) if k % len(points) in new) % len(points)
            hor, ver = (new[a][0], new[b][0]) if new[a][1] == "h" else (new[b][0], new[a][0]); corner = (hor[0], ver[1])
            q = lerp(new[a if (i - 1) % len(points) == a else b][0], corner, f)
        out.append(((q[0] + lean * q[1], q[1]), typ))
    return out

def sharp_points(segs, keep, parts):
    """The sharp outline with the extra points that the round one needs."""
    parts = dict(zip(keep, parts)); out = []
    for i, s in enumerate(segs):
        p = s[0]; typ = "line" if len(segs[i - 1]) == 2 else "qcurve"
        out += [(p, typ), *[(p, None)] * parts[i], (p, "qcurve")] if i in parts else [(p, typ)]
        if len(s) == 3: out.append((s[1], None))
    return out

def bend(s, p0, p2):
    """The middle point of curve s after an end moved to p0 or p2. The direction at the other end stays, so no kink appears there."""
    c = s[1]
    for was, now, fixed in ((s[2], p2, s[0]), (s[0], p0, s[2])):
        v, u = sub(now, was), sub(s[1], fixed); h = u[0] * u[0] + u[1] * u[1]
        if h: k = (v[0] * u[0] + v[1] * u[1]) / h / 2; c = (c[0] + u[0] * k, c[1] + u[1] * k)
    return c

def round_contour(segs, keep, stop, parts, radius, over=None, others=()):
    """Returns (sharp points, round points), structurally identical."""
    n = len(segs); L = [seg_length(s) for s in segs]; parts = dict(zip(keep, parts))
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
    longer = list(segs) if over is not None else None
    for i in cut if over is not None else ():             # a stroke end: two corners that share a short cut
        j = (i + 1) % n
        if j == i or j not in cut or len(segs[i]) != 2 or not L[i]: continue
        a, b = segs[i][0], segs[j][0]
        if not END_TURN[0] <= theta[i] + theta[j] <= END_TURN[1] or cut[i][0] + cut[j][0] < END_ROUND * L[i]: continue
        before, after = (i - 1) % n, j
        while not L[before] and before != j: before = (before - 1) % n
        while not L[after] and after != i: after = (after + 1) % n
        if before == j or after == i or before == after: continue
        if abs(b[1] - a[1]) > 0.1 * L[i]: continue         # only an end that stands on a line of the text; a sideways end would change the spacing
        if min(walk(i, -1), walk(j, 1)) < END_SIDE * L[i]: continue          # a short side: the edge of a bar, not the end of a stroke
        d1, d2 = tangent(segs, i - 1, True), tangent(segs, j, False); h1, h2 = math.hypot(*d1), math.hypot(*d2)
        if not (h1 and h2): continue
        d1, d2 = (d1[0] / h1, d1[1] / h1), (d2[0] / h2, d2[1] / h2)
        normal = ((b[1] - a[1]) / L[i], (a[0] - b[0]) / L[i])
        if normal[0] * (d1[0] - d2[0]) + normal[1] * (d1[1] - d2[1]) < 0: normal = (-normal[0], -normal[1])    # points out of the stroke
        r = (cut[i][0] / share[i] + cut[j][0] / share[j]) / 2
        reach = min(END_AREA * r, over); mid = lerp(a, b, 0.5)
        ahead = [g for g in ((q[0] - mid[0]) * normal[0] + (q[1] - mid[1]) * normal[1] for q in others
                             if abs((q[0] - mid[0]) * normal[1] - (q[1] - mid[1]) * normal[0]) <= L[i]) if 0 < g < END_NEAR * L[i]]
        if ahead: reach = min(reach, END_GAP * min(ahead))  # a dot or another part is close: keep the gap
        v = (normal[0] * reach, normal[1] * reach)          # straight out, so a slanted leg does not move sideways into its neighbour
        shift = lambda q: (q[0] + v[0], q[1] + v[1])
        k = (before + 1) % n
        while k != after: longer[k] = tuple(shift(q) for q in longer[k]); k = (k + 1) % n
        s = longer[before]; end = shift(s[-1]); longer[before] = (s[0], end) if len(s) == 2 else (s[0], bend(s, s[0], end), end)
        s = longer[after]; start = shift(s[0]); longer[after] = (start, s[1]) if len(s) == 2 else (start, bend(s, start, s[2]), s[2])
    if longer is not None: return round_contour(longer, keep, stop, list(parts.values()), radius)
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
            soft += [(p1, typ), *((q, None) for q in arc(p1, x, p2, th, parts[i])), (p2, "qcurve")]
            sharp += [(p, typ), *[(p, None)] * parts[i], (p, "qcurve")]
        else:
            soft.append((trimmed[i][0], typ)); sharp.append((p, typ))
        if len(segs[i]) == 3:
            soft.append((trimmed[i][1], None)); sharp.append((segs[i][1], None))
    return sharp, soft


# --- thicker bars ----------------------------------------------------------
def bowls(contours, lean=0.0):
    """A letter built like B: which contours are its two counters, and its measures. None if it is not one."""
    boxes = []
    for c in contours:
        p = [(xy[0] - lean * xy[1], xy[1]) for xy, typ in c if typ]
        if not p: return None
        boxes.append((min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)))
    if len(boxes) < 3: return None
    o = max(range(len(boxes)), key=lambda i: (boxes[i][2] - boxes[i][0]) * (boxes[i][3] - boxes[i][1])); O = boxes[o]
    inner = [i for i, b in enumerate(boxes) if i != o and b[0] > O[0] and b[2] < O[2] and b[1] > O[1] and b[3] < O[3]]
    if len(inner) != 2: return None
    t, b = sorted(inner, key=lambda i: -boxes[i][1]); T, B = boxes[t], boxes[b]
    if T[1] <= B[3] or min(T[2], B[2]) - max(T[0], B[0]) < 0.6 * min(T[2] - T[0], B[2] - B[0]): return None
    return dict(t=t, b=b, stem=T[0] - O[0], top=O[3] - T[3], mid=T[1] - B[3], bot=B[1] - O[1], tc=T[3] - T[1], bc=B[3] - B[1])

def flat_edge(contour, top):
    """The points on the flat top or bottom edge of a counter, curve handles included. () if it is not flat."""
    ys = [xy[1] for xy, typ in contour if typ]; y = max(ys) if top else min(ys); xs = [xy[0] for xy, _ in contour]
    idx = [i for i, (xy, _) in enumerate(contour) if abs(xy[1] - y) < 0.5]; on = [contour[i][0][0] for i in idx if contour[i][1]]
    return tuple(idx) if len(on) >= 2 and max(on) - min(on) > 0.2 * (max(xs) - min(xs)) else ()

def bar_factor(m, bars):
    """The share of the thick master's change that a master needs."""
    k = max(0.0, (BAR * m["stem"] - (m["top"] + m["bot"]) / 2) / bars["gain"])
    return min(k, COUNTER * m["tc"] / bars["loss"])

def plan_bars(default, thick, names):
    """Point moves per glyph (thick master minus default), the B-like glyphs, and how B responds."""
    a, b = GlyphSet(default + "/glyphs"), GlyphSet(thick + "/glyphs"); delta, waist = {}, {}
    code = {}
    for n in a.keys():
        g = Glyph(); a.readGlyph(n, g); code[n] = getattr(g, "unicodes", None) or []
    def letter(n):                                         # alternates such as "ka.bgr" follow their letter
        u = code[n] or code.get(n.split(".")[0]) or []
        return unicodedata.category(chr(u[0])) in BAR_KINDS if u else "comb" not in n and not n.startswith("diagonalbar")
    for n in names or a.keys():
        if not letter(n): continue
        ca, cb = read(a, n)[1], read(b, n)[1]
        if [len(c) for c in ca] != [len(c) for c in cb]: raise SystemExit(f"{n}: the {BAR_AXIS} master does not match the default one")
        d = [[(q[0][0] - p[0][0], q[0][1] - p[0][1]) for p, q in zip(c1, c2)] for c1, c2 in zip(ca, cb)]
        if any(abs(v) > 0.01 for c in d for xy in c for v in xy): delta[n] = d
        m = bowls(ca)
        if m:
            edges = flat_edge(ca[m["t"]], False), flat_edge(ca[m["b"]], True)
            if all(edges): waist[n] = (m["t"], edges[0], m["b"], edges[1])
    m0, m1 = bowls(read(a, BAR_GLYPH)[1]), bowls(read(b, BAR_GLYPH)[1])
    bars = dict(delta=delta, waist=waist, gain=(m1["top"] + m1["bot"] - m0["top"] - m0["bot"]) / 2, loss=m0["tc"] - m1["tc"])
    bars["k0"] = bar_factor(m0, bars); return bars

def thicker_bars(n, contours, bars, k, lean):
    """The contours of a glyph with thicker bars."""
    out = contours
    if k > 0 and n in bars["delta"]:
        out = [[((xy[0] + k * (dx + lean * dy), xy[1] + k * dy), typ) for (xy, typ), (dx, dy) in zip(c, d)] for c, d in zip(contours, bars["delta"][n])]
    if n in bars["waist"]:
        m, was = bowls(out, lean), bowls(contours, lean); t, upper, b, lower = bars["waist"][n]
        if m and was and (m["t"], m["b"]) == (t, b):
            need = max(0.0, MIDDLE * (m["top"] + m["bot"]) / 2 - m["mid"]) / 2; out = [list(c) for c in out]
            spare = lambda key: WAIST * min(1.0, max(0.0, (was[key] / was["stem"] - WAIST_NONE) / (1 - WAIST_NONE)))
            room = lambda key: max(0.0, m[key] - (1 - COUNTER - spare(key)) * was[key])
            for ci, idx, dy in ((t, upper, min(need, room("tc"))), (b, lower, -min(need, room("bc")))):
                ys = [out[ci][i][0][1] for i in idx if out[ci][i][1]]
                if max(ys) - min(ys) > 3: continue                 # not flat in this master
                for i in idx: xy, typ = out[ci][i]; out[ci][i] = ((xy[0] + lean * dy, xy[1] + dy), typ)
    return out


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
    gs = GlyphSet(ufo + "/glyphs"); out = {}; width = stem(gs)
    for n in names or gs.keys():
        segs = [to_segments(c) for c in read(gs, n)[1]]
        if segs:
            out[n] = [(keep, stop, parts, find_arms(s, keep) if n in ARMS and keep and all(len(x) == 2 for x in s) else (),
                       not keep and bool(s) and is_dot(segs, k, width)) for k, ((keep, stop, parts), s) in enumerate(zip(find_corners(segs), segs))]
    return out

def stem(gs):
    c = read(gs, STEM_GLYPH)[1][0]
    return abs(c[-1][0][0] - c[0][0][0])

def smaller(g, contours, f):
    """Scale a mark towards its top; the space on both sides stays, so the advance shrinks with it."""
    xs = [xy[0] for c in contours for xy, _ in c]; top = max(xy[1] for c in contours for xy, _ in c); x0 = min(xs)
    g = copy.copy(g); g.width = round(g.width - (max(xs) - x0) * (1 - f))
    return g, [[((x0 + (x - x0) * f, top + (y - top) * f), typ) for (x, y), typ in c] for c in contours]

def build_master(job):
    src, dst, corners, names, bars = job
    gs = GlyphSet(src + "/glyphs"); width = stem(gs); radius = width * RADIUS; lean = SLANT if "slnt-10" in src else 0.0
    letter = bowls(read(gs, BAR_GLYPH)[1], lean)
    # the masters of the fine-tuning axes only hold a difference to the default master, so they follow it
    k = bars["k0"] if "Parametric Axes" in src or not letter else bar_factor(letter, bars)
    over = OVERSHOOT * max(0.0, -min(xy[1] for c in read(gs, "o")[1] for xy, typ in c if typ))
    heavy = min(1.0, max(0.0, (width / UPM - QUOTE_FROM) / (QUOTE_FULL - QUOTE_FROM)))
    quote = 1 - (1 - QUOTE) * heavy
    changes = lambda n: n in QUOTES and quote < 0.995 or n in bars["delta"] or n in bars["waist"] or any(keep or dot for keep, *_, dot in corners.get(n, ()))
    r, w = UFOReader(src), UFOWriter(dst, formatVersion=3)
    info = Glyph(); r.readInfo(info); w.writeInfo(info)
    w.writeGroups(r.readGroups()); w.writeKerning(r.readKerning()); w.writeLib(r.readLib())
    base = w.getGlyphSet(); soft = w.getGlyphSet(LAYER, defaultLayer=False)
    wanted = set(names or gs.keys())                       # unchanged files are left alone
    for n in set(base.keys()) - wanted: base.deleteGlyph(n)
    for n in set(soft.keys()) - {n for n in wanted if changes(n)}: soft.deleteGlyph(n)
    for n in sorted(wanted):
        g, contours, comps = read(gs, n)
        if not changes(n):
            base.writeGlyph(n, g, draw(contours, comps)); continue
        a, b = [], []
        thick = thicker_bars(n, contours, bars, k, lean)
        plan = corners.get(n) or [((), (), (), (), False)] * len(contours)
        for ci, (c, c2, (keep, stop, parts, arms, dot)) in enumerate(zip(contours, thick, plan)):
            s, q = c, c2
            if keep:
                s = sharp_points(to_segments(c), keep, parts); segs = to_segments(c2)
                rest = [xy for o, c3 in enumerate(thick) if o != ci for xy, _ in c3]
                q = round_contour(thicken(segs, arms, ARM * width) if arms else segs, keep, stop, parts, radius, over, rest)[1]
            if dot: q = round_dot(c2)
            a.append(s); b.append(q)
        g2 = g
        if n in QUOTES and quote < 0.995 and not comps: g2, b = smaller(g, b, quote)
        base.writeGlyph(n, g, draw(a, comps)); soft.writeGlyph(n, g2, draw(b, comps))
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
    home = ds.findDefault().location; top = max(a.maximum for a in ds.axes if a.tag == BAR_AXIS); axis = next(a.name for a in ds.axes if a.tag == BAR_AXIS)
    thick = next(s for s in ds.sources if s.location[axis] == top and all(v == home[x] for x, v in s.location.items() if x != axis))
    bars = plan_bars(default, os.path.join(root, thick.filename), names)
    print(f"bars: {len(bars['delta'])} glyphs follow {os.path.basename(thick.filename)}; waist raised in {' '.join(sorted(bars['waist']))}")
    print(f"{sum(len(k) for g in corners.values() for k, *_ in g)} corners in {len(corners)} drawn glyphs")
    os.makedirs(a.out, exist_ok=True); jobs = []
    for s in list(ds.sources):
        name = os.path.basename(s.filename)
        jobs.append((os.path.join(root, s.filename), os.path.join(a.out, name), corners, names, bars))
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
