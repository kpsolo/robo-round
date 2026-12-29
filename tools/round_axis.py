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
import argparse, glob, math, os, shutil, sys, unicodedata
from concurrent.futures import ProcessPoolExecutor
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.ufoLib import UFOReader, UFOWriter
from fontTools.ufoLib.glifLib import GlyphSet

LAYER = "rond100"
CORNER = math.radians(30)      # smaller turns are treated as smooth (35 left one corner of 4 and of Z sharp)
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
END_BEND = math.radians(float(os.environ.get("ROUND_END_BEND", 110)))   # at a sideways stroke end a cut may follow the side this far round a bend
AWAY = tuple(float(v) for v in os.environ.get("ROUND_AWAY", "5 0.4").split())   # a side that bends away from its corner by more than so many
# degrees under the cut (the flared foot of a) is spread over this share of the round end, see round_contour; empty: off
SPLITS = int(os.environ.get("ROUND_SPLITS", 3))   # so many curves on each side of a corner get a point more, so the shapes between sharp and round stay smooth
SPLIT_FOLLOW = float(os.environ.get("ROUND_SPLIT_FOLLOW", 0.6))   # how far that point follows the end of the cut in the sharp outline, from the middle
# of its curve (0) to the end of the cut (1). At 1 the shapes between sharp and round are smoothest; but the place then differs from master
# to master, and that bends the sharp styles between masters a little (2.6 units measured at 1).
END_SPLIT = float(os.environ.get("ROUND_END_SPLIT", 0.5))   # how the cut of a sideways end is shared: 0 the same radius for both corners, 1 half the cut each
END_NEAR = 4                   # when the dot is nearer than this many stroke widths
QUOTES = "quoteright quoteleft quotedblright quotedblleft apostrophemod quotesinglbase quotedblbase".split()
LOW_QUOTES = "quotesinglbase quotedblbase".split()   # these sit on the baseline, so they shrink towards it
QUOTE = 0.72             # size of the apostrophe and curly quotes in heavy masters, as a share of the drawn size
QUOTE_FROM, QUOTE_FULL = 0.091, 0.163     # stem as a share of the em: Regular (full size) and weight 800 (QUOTE)
UPM = 2048
QUOTE_DROP = float(os.environ.get("ROUND_QUOTE_DROP", 120))   # the raised quotes and the apostrophe stand this much lower when round, in units
QUOTE_ANCHOR = float(os.environ.get("ROUND_QUOTE_ANCHOR", 0))  # they shrink towards this height: 1 their top, 0 their lower end
TRIM = float(os.environ.get("ROUND_TRIM", 0.8))   # a heavy round letter gives back this share of the side room that rounding opened
TRIM_KINDS = ("Lu", "Ll", "Lo")
TRIM_FROM = float(os.environ.get("ROUND_TRIM_FROM", 0.03))   # stem as a share of the em where letters start to give room back (Regular is 0.091, so it gives back 46% of TRIM)
BOWL = float(os.environ.get("ROUND_BOWL", 1.0))   # the bowl of я follows its leg: it moves in by this share of what rounding took off the leg
BOWLS = {"ya": -1, "Ya": -1}                      # letter -> side the leg points to (-1 left)
ARM_OUT = float(os.environ.get("ROUND_ARM_OUT", 0.4))   # in heavy round masters the arm of r is longer by this share of its length; the letter is as much wider
ARMS_OUT = {"r": (1.0, None)}                       # letter -> (share of ARM_OUT, the one contour to stretch or None for all)
K_OUT = float(os.environ.get("ROUND_K_OUT", 0.15))   # in heavy round masters the upper arm of k ends this share of its length further out,
K_OUTS = ("k", "ka")                                 # at the thickness ARM: its pointed corner is cut off, so it stopped short of the leg
JOG = 0.25               # a step shorter than this many stems where a stroke meets a tail (y, у) ...
JOINS = tuple(os.environ.get("ROUND_JOINS", "y").split())
JOIN = float(os.environ.get("ROUND_JOIN", 0.3))   # ... is blended away when round and heavy: the tail runs into the side this many stems up
X_OUT = float(os.environ.get("ROUND_X_OUT", 0.6))    # in heavy round masters the strokes of x lie flatter: their ends move out by this share of what rounding took off that side
X_EVEN = float(os.environ.get("ROUND_X_EVEN", 1.0))   # ... and get this share of the way to one thickness: in Black one is a third thicker, so its round ends are bigger and x seems to lean
X_OUTS = ("x", "X")                                  # ... at the same thickness; rounding cuts their pointed corners, a quarter of the width in wide Black (х, Х and Χ are made from them)
# Places where axes are moved together and the round design gets a drawing of its own, made from the masters named (without
# RobotoFlex_ and .ufo; *0.5 goes half way to a master). Thin stems are XOPQ 27, thick ones 175; thin bars YOPQ 25, thick ones 135.
# All ends of these two axes at weight 1000 (text and large optical size) and at weight 700 (large size), and both thin at Regular
ENDS = ("XOPQ27", "XOPQ175", "YOPQ25", "YOPQ135", "XOPQ27+YOPQ25", "XOPQ27+YOPQ135", "XOPQ175+YOPQ25", "XOPQ175+YOPQ135")
CORRECT = os.environ.get("ROUND_CORRECT", " ".join(["XOPQ27+YOPQ25"] + [f"{w}+{e}" for w in ("wght1000", "opsz144_wght700", "opsz144_wght1000") for e in ENDS])).split()
COLLAPSE = 0.35          # where two fine-tuning axes are added, a letter is left out of the drawing when a stroke keeps less than this share of
                         # what the stems keep: the sum can go past zero and turn a thin stroke inside out (the tail of Q, thin stems and bars)
NO_CAPS = tuple(os.environ.get("ROUND_NO_CAPS", "r").split())   # letters whose sideways ends keep the plain corner rounding
STOPS = "comma period semicolon colon ellipsis".split()
STOP_TRIM = float(os.environ.get("ROUND_STOP_TRIM", 0.5))   # these marks give back this share of their left side room when round, in every weight
CLOSE = 0.3              # ... but a kerned pair keeps this share of the gap in "nn" (the checks ask for 0.2 in every style,
                         # also between masters), and
CLOSE_DOTS = 20          # a neighbour of ї this many units (the check asks for 12), kerned or not
# Between masters the kerning can be much tighter than at the masters, where the guard cannot see it: at opsz 144,
# weight 700, width 25, "ОУ" has -44 against -15 and -17 at the masters around it. So the masters named in TIGHT_IN
# count every pair as kerned as tightly, in gaps of "nn", as in the tightest master named in TIGHT_FROM.
TIGHT_FROM, TIGHT_IN = "opsz144", ("opsz144", "wdth25")
# A master between two others on the weight axis gives back at most the mean of the two. More would add to every
# style beside it (at opsz 144, weight 700, width 25 it put "РА" at 16% of "нн").
BETWEEN = {"RobotoFlex_opsz144_wght700.ufo": ("RobotoFlex_opsz144.ufo", "RobotoFlex_opsz144_wght1000.ufo")}
BAND, REACH = 24, 5      # the gap of a pair is measured in bands this high, and across this many bands
HOLE = (0.6, 1.2)        # a counter with corners (д, я, A) is rounded when it is smaller than this many stems: fully, not at all
HOLE_ROUND = 0.8         # ... with this share of the largest radius that fits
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
    """Per contour: (nodes to round, nodes a cut must not pass, curves per rounded node, corners of a counter with
    their curves). Node i starts segment i."""
    polys = [flatten(c) if c else None for c in contours]
    areas = [area(q) if q else 0 for q in polys]
    # a hole lies inside a contour drawn in the opposite direction
    hole = [any(k != i and areas[k] * areas[i] < 0 and abs(areas[k]) > abs(areas[i]) and all(covered(p, polys[k]) for p in q[::4])
                for k in range(len(polys)) if polys[k]) if q else False for i, q in enumerate(polys)]
    out = []
    for ci, segs in enumerate(contours):
        if not segs: out.append(((), (), (), ())); continue
        keep, stop, parts, inner = [], [], [], []
        side = -1 if (areas[ci] > 0) != hole[ci] else 1     # some sources are drawn in reverse
        for i in range(len(segs)):
            a = side * turn(tangent(segs, i - 1, True), tangent(segs, i, False))
            p = segs[i][0]
            if abs(a) < CORNER or not seg_length(segs[i]): continue
            hidden = any(q and k != ci and not hole[k] and covered(p, q) for k, q in enumerate(polys))
            if a > 0 and not hidden: keep.append(i); parts.append(max(2, math.ceil(a / ARC - 0.05)))
            else:
                stop.append(i)
                if hole[ci] and a < 0: inner.append((i, max(2, math.ceil(-a / ARC - 0.05))))
        out.append((tuple(keep), tuple(stop), tuple(parts), tuple(inner) if not keep else ()))
    return out

def arc(p1, x, p2, th, n):
    """Off-curve points of n curves for an arc that turns by th from p1 to p2; the tangents meet at x."""
    h = math.tan(th / 2); out = []
    for k in range(n):
        phi = (k + 0.5) * th / n; r = 1 / math.cos(th / 2 / n); u, v = r * math.cos(phi) - 1, r * math.sin(phi)
        c = u / (math.cos(th) - 1); b = (v - c * math.sin(th)) / h            # on a unit circle: q = p1 + b (x - p1) + c (p2 - p1)
        out.append(tuple(p1[i] + b * (x[i] - p1[i]) + c * (p2[i] - p1[i]) for i in (0, 1)))
    return out

def arc_at(p1, x, p2, th, phi, r=1.0, slope=False):
    """The point of that arc after a turn of phi (r > 1: off the arc, for a control point), or its direction there."""
    h = math.tan(th / 2); u, v = (-math.sin(phi), math.cos(phi)) if slope else (r * math.cos(phi) - 1, r * math.sin(phi))
    c = u / (math.cos(th) - 1); b = (v - c * math.sin(th)) / h
    return tuple((0 if slope else p1[i]) + b * (x[i] - p1[i]) + c * (p2[i] - p1[i]) for i in (0, 1))

def arc_part(p1, x, p2, th, fa, fb, n=1):
    """Off-curve points of n curves for the part of that arc between the turns fa and fb."""
    step = (fb - fa) / n
    return [arc_at(p1, x, p2, th, fa + (k + 0.5) * step, 1 / math.cos(step / 2)) for k in range(n)]

def arc_turn(p1, x, p2, th, d, last):
    """How far round the arc its direction is d: the first such place, or the last. 0 (or th) when it never is."""
    def side(phi):
        v = arc_at(p1, x, p2, th, phi, slope=True); return v[0] * d[1] - v[1] * d[0]
    grid = [th * k / 48 for k in range(49)]
    if last: grid = grid[::-1]
    d0, d9 = arc_at(p1, x, p2, th, 0.0, slope=True), arc_at(p1, x, p2, th, th, slope=True)
    way = turn(d, d9) if last else turn(d0, d)             # a side that bends the other way (a counter) has no such place
    if way * turn(d0, d9) <= 0 or abs(way) > th: return th if last else 0.0
    for a, b in zip(grid, grid[1:]):
        if side(a) * side(b) <= 0:
            for _ in range(30):
                m = (a + b) / 2
                if side(a) * side(m) <= 0: b = m
                else: a = m
            v = arc_at(p1, x, p2, th, a, slope=True)
            if v[0] * d[0] + v[1] * d[1] > 0: return (a + b) / 2
    return th if last else 0.0

def blossom(f, a, b): return lerp(lerp(f[0], f[1], a), lerp(f[1], f[2], a), b)

def split_plan(segs, keep, stop):
    """The curves that get a point more: up to SPLITS on each side of a rounded corner. A cut that runs along a curve
    ends inside one of them; with a point there the round outline can follow the sharp one up to it."""
    n = len(segs); out = set(); ends = set(keep) | set(stop)
    for i in keep if n > 2 and SPLITS else ():
        for step in (-1, 1):                               # a short straight piece on the way is passed
            j = (i - 1) % n if step < 0 else i; found = 0
            for _ in range(SPLITS + 2):
                if len(segs[j]) == 3: out.add(j); found += 1
                if found == SPLITS or (j if step < 0 else (j + 1) % n) in ends: break
                j = (j + step) % n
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

def thicken(segs, arms, target, out=0.0):
    """Move both sides of each arm apart until it is target thick. Straight outlines only.
    With out, the end of the arm first moves that share of its length away from the stem, and the arm is then
    made exactly target thick, thinner if need be."""
    p = [s[0] for s in segs]; n = len(p)
    for i in arms:
        a, b, a2, b2, a3, b3 = (p[(i + k) % n] for k in (0, 1, -1, 2, -2, 3))
        shift = out * (a[0] - a2[0] + b[0] - b2[0]) / 2
        a, b = (a[0] + shift, a[1]), (b[0] + shift, b[1])
        u, v = sub(a2, a), sub(b2, b); cut = b[0] - a[0]
        thick = abs(cut) * (abs(u[1]) / math.hypot(*u) + abs(v[1]) / math.hypot(*v)) / 2
        if thick >= target and not out: continue
        move = cut * (target / thick - 1) / 2
        na, nb = (a[0] - move, a[1]), (b[0] + move, b[1])
        if out:                                            # both sides along the middle line of the moved arm
            u = v = sub(lerp(a2, b2, 0.5), lerp(a, b, 0.5)); half = math.copysign(target * math.hypot(*u) / abs(u[1]) / 2, cut)
            na, nb = ((a[0] + b[0]) / 2 - half, a[1]), ((a[0] + b[0]) / 2 + half, b[1]); move = max(abs(na[0] - a[0]), abs(nb[0] - b[0]))
        ends = meet(na, u, a2, sub(a3, a2)), meet(nb, v, b2, sub(b3, b2))
        for k, q, old in ((-1, ends[0], a2), (2, ends[1], b2)):
            if q is None or dist(q, old) > 6 * abs(move) + abs(shift) + 1: raise SystemExit("an arm of K or Zhe has an unexpected outline")
            p[(i + k) % n] = q
        p[i], p[(i + 1) % n] = na, nb
    return [(p[i], p[(i + 1) % n]) for i in range(n)]

def unjog(segs, reach):
    """Blend away the short step where a straight side meets the curve of a tail: the inner corner it leaves is never
    rounded, and in heavy round styles it shows as a notch. The last curve of the tail is redrawn to run into the
    side, reach units up it. The points stay; only their places change."""
    segs = list(segs); n = len(segs)
    for i in range(n):
        before, step, after = segs[i - 1], segs[i], segs[(i + 1) % n]
        if len(step) != 2 or {len(before), len(after)} != {2, 3} or not 0 < dist(*step) < JOG * reach / JOIN: continue
        flip = len(before) == 3                       # the curve comes first: work on the outline read backwards
        line, curve = (after, before[::-1]) if flip else (before[::-1], after)
        a = lerp(line[0], line[1], min(0.4, reach / dist(*line)))
        mid = meet(a, sub(line[0], line[1]), curve[2], sub(curve[1], curve[2]))
        if mid is None or dist(mid, a) < 4 or dist(mid, curve[2]) < 4: continue
        a2 = lerp(a, mid, 2 / dist(mid, a))
        if (mid[0] - a[0]) * (line[0][0] - line[1][0]) + (mid[1] - a[1]) * (line[0][1] - line[1][1]) <= 0: continue
        curve, line = (a2, mid, curve[2]), (a, line[1])
        segs[i - 1], segs[i], segs[(i + 1) % n] = (curve[::-1], (a2, a), line) if flip else (line[::-1], (a, a2), curve)
    return segs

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

def sharp_points(segs, keep, parts, split=((), {})):
    """The sharp outline with the extra points that the round one needs. split: the curves with a point more, and where it lies."""
    parts = dict(zip(keep, parts)); out = []; flags, tau = split
    for i, s in enumerate(segs):
        p = s[0]; typ = "line" if len(segs[i - 1]) == 2 else "qcurve"
        out += [(p, typ), *[(p, None)] * parts[i], (p, "qcurve")] if i in parts else [(p, typ)]
        if len(s) == 3 and i in flags: t = tau.get(i, 0.5); out += [(blossom(s, 0.0, t), None), (seg_point(s, t), "qcurve"), (blossom(s, t, 1.0), None)]
        elif len(s) == 3: out.append((s[1], None))
    return out

def bend(s, p0, p2):
    """The middle point of curve s after an end moved to p0 or p2. The direction at the other end stays, so no kink appears there."""
    c = s[1]
    for was, now, fixed in ((s[2], p2, s[0]), (s[0], p0, s[2])):
        v, u = sub(now, was), sub(s[1], fixed); h = u[0] * u[0] + u[1] * u[1]
        if h: k = (v[0] * u[0] + v[1] * u[1]) / h / 2; c = (c[0] + u[0] * k, c[1] + u[1] * k)
    return c

def round_contour(segs, keep, stop, parts, radius, over=None, others=(), caps=False):
    """Returns (sharp points, round points), structurally identical."""
    n = len(segs); L = [seg_length(s) for s in segs]; parts = dict(zip(keep, parts))
    theta = {i: min(max(abs(turn(tangent(segs, i - 1, True), tangent(segs, i, False))), 0.05), math.radians(150)) for i in keep}
    share = {i: math.tan(th / 2) for i, th in theta.items()}
    ends = set()                                          # the two corners of every stroke end that points sideways (a hook, a tail)
    for i in keep if caps else ():                        # only in letters and digits: the tail of a comma stays thin
        j = (i + 1) % n
        if j in theta and j != i and len(segs[i]) == 2 and L[i] and END_TURN[0] <= theta[i] + theta[j] <= END_TURN[1] \
                and abs(segs[j][0][1] - segs[i][0][1]) > 0.1 * L[i]: ends |= {i, j}      # one that stands on a line is lengthened below instead
    def walk(i, step):
        """Longest cut allowed from node i in one direction."""
        BEND = END_BEND if i in ends else globals()["BEND"]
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
                even = run * share[i] / (share[i] + share[k])
                return even + (run / 2 - even) * END_SPLIT if i in ends and k in ends else even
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
    if longer is not None: return round_contour(longer, keep, stop, list(parts.values()), radius, caps=caps)
    new = list(segs); arcs = {}; tfs, tbs = {}, {}
    for i, (d, th) in cut.items():
        left, k = d, i                                    # forwards from the corner
        for _ in range(n):
            if L[k] > left or L[k] and k == (i - 1) % n: break
            left -= L[k]; k = (k + 1) % n
        s = new[k]; t = seg_param(segs[k], left)
        if len(s) == 3:                                   # keep the part after t
            full = segs[k]; p2 = seg_point(full, t); s = (p2, lerp(full[1], full[2], t), s[2])
        else: p2 = seg_point(segs[k], t); s = (p2, s[1])
        tfs[i] = t; new[k] = s; j = i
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
        full, cur = segs[k], trimmed[k]; p1 = seg_point(full, t); tbs[i] = t
        if len(full) == 3:
            # the start may already have been trimmed by the previous corner
            t0 = min((u / 64 for u in range(65)), key=lambda u: dist(seg_point(full, u), cur[0]))
            t0 = min(t0, t)
            ctrl = lerp(lerp(full[0], full[1], t), lerp(full[1], full[2], t), t0)
            cur = (cur[0], ctrl, p1)
        else: cur = (cur[0], p1)
        trimmed[k] = cur; j = (k + 1) % n
        while j != i: trimmed[j] = (p1,) * len(segs[j]); j = (j + 1) % n
        arcs[i][0] = p1; arcs[i].append(seg_dir(cur, True) or tangent(segs, k, True)); arcs[i].append(k)
    flags = split_plan(segs, keep, stop); geo = {}; role = {}; node = {}; tau = {}; span = {}
    mid_dir = lambda j: (lambda f: sub(lerp(f[1], f[2], 0.5), lerp(f[0], f[1], 0.5)) if dist(f[0], f[2]) > 0.5 else tangent(segs, j, True))(segs[j])
    for i in cut:
        p1, p2, d2, th, kf, d1, kb = arcs[i]
        cross = d1[0] * d2[1] - d1[1] * d2[0]; x = segs[i][0]
        if abs(cross) > 1e-6 * (math.hypot(*d1) * math.hypot(*d2) + 1e-9):
            # where the two tangents meet: must lie ahead of p1 and behind p2
            u = ((p2[0]-p1[0]) * d2[1] - (p2[1]-p1[1]) * d2[0]) / cross
            v = ((p2[0]-p1[0]) * d1[1] - (p2[1]-p1[1]) * d1[0]) / cross
            c = (p1[0] + d1[0] * u, p1[1] + d1[1] * u)
            if u > 0 and v < 0 and max(dist(c, p1), dist(c, p2)) < 3 * cut[i][0] + 1: x = c
        th = min(max(abs(turn(d1, d2)), 0.05), math.radians(170))
        geo[i] = (p1, x, p2, th); span[i] = [0.0, th]
    # A cut that runs along a curved side: each curve it covers becomes the part of the arc that turns the same way,
    # and the curve it ends in is split there. So sharp and round have the same directions at every point,
    # and the shapes between them have no kink.
    for i in cut:                                          # the side before the corner
        g = geo[i]; th = g[3]; kb = arcs[i][6]; run = []; j = kb; way = 1 if turn(tangent(segs, i - 1, True), tangent(segs, i, False)) > 0 else -1
        while j != i: run.append(j); j = (j + 1) % n
        if not run or not all(j in flags for j in run if len(segs[j]) == 3): continue
        ang = lambda d, lo: min(max(arc_turn(*g, d, False), lo), th / 2)
        prev = 0.0
        if len(segs[kb]) == 3:
            prev = ang(tangent(segs, kb, True), 0.0)
            role[kb] = (trimmed[kb][1], g[0], arc_part(*g, 0.0, prev)[0]); tau[kb] = 0.5 + SPLIT_FOLLOW * (tbs[i] - 0.5)
        # The side bends away from the corner, like the flare at the foot of a: no part of the arc turns that way. With all its
        # points in one place, the flare stood at half its size beside a half round corner in the shapes between: a bump.
        # Now each piece takes a part of the arc, by its length. Between sharp and round the bend out and the bend in
        # cancel, and the side runs straight into the corner.
        away = AWAY and len(run) > 1 and min(way * turn(arcs[i][5], tangent(segs, j, True)) for j in run[1:]) < -math.radians(AWAY[0])
        total = sum(L[j] for j in run[1:]) or 1.0; done = 0.0
        for j in run[1:]:
            node[j] = arc_at(*g, prev) if prev else g[0]
            if away:
                done += L[j]; pe = max(prev, AWAY[1] * th * done / total); pm = (prev + pe) / 2
            elif len(segs[j]) == 2: continue
            else: pm = ang(mid_dir(j), prev); pe = ang(tangent(segs, j, True), pm)
            if len(segs[j]) == 3: role[j] = (arc_part(*g, prev, pm)[0], arc_at(*g, pm), arc_part(*g, pm, pe)[0])
            prev = pe
        span[i][0] = prev
    for i in cut:                                          # the side after it
        g = geo[i]; th = g[3]; kf = arcs[i][4]; run = [i]; j = i
        while j != kf: j = (j + 1) % n; run.append(j)
        if not all(j in flags and j not in role for j in run if len(segs[j]) == 3): continue
        ang = lambda d, hi: max(min(arc_turn(*g, d, True), hi), th / 2)
        nxt = th
        if len(segs[kf]) == 3:
            nxt = ang(tangent(segs, kf, False), th)
            role[kf] = (arc_part(*g, nxt, th)[0], g[2], trimmed[kf][1]); tau[kf] = 0.5 + SPLIT_FOLLOW * (tfs[i] - 0.5)
        if kf != i: node[kf] = arc_at(*g, nxt) if nxt < th else g[2]
        way = 1 if turn(tangent(segs, i - 1, True), tangent(segs, i, False)) > 0 else -1
        away = AWAY and len(run) > 1 and min(way * turn(tangent(segs, j, False), arcs[i][2]) for j in run[:-1]) < -math.radians(AWAY[0])
        total = sum(L[j] for j in run[:-1]) or 1.0; done = 0.0
        for j in run[-2::-1]:
            if away:
                done += L[j]; ps = min(nxt, th - AWAY[1] * th * done / total); pm = (ps + nxt) / 2
                if len(segs[j]) == 3: role[j] = (arc_part(*g, ps, pm)[0], arc_at(*g, pm), arc_part(*g, pm, nxt)[0])
                nxt = ps
            elif len(segs[j]) == 3:
                pm = ang(mid_dir(j), nxt); ps = ang(tangent(segs, j, False), pm)
                role[j] = (arc_part(*g, ps, pm)[0], arc_at(*g, pm), arc_part(*g, pm, nxt)[0]); nxt = ps
            if j != i: node[j] = arc_at(*g, nxt) if nxt < th else g[2]
        span[i][1] = nxt
    soft = []
    for i in range(n):
        typ = "line" if len(segs[i - 1]) == 2 else "qcurve"
        if i in cut:
            g = geo[i]; fa, fb = span[i]
            soft += [(arc_at(*g, fa) if fa else g[0], typ), *((q, None) for q in arc_part(*g, fa, fb, parts[i])), (arc_at(*g, fb) if fb < g[3] else g[2], "qcurve")]
        else:
            soft.append((node.get(i, trimmed[i][0]), typ))
        if len(segs[i]) == 3 and i in flags:
            f = trimmed[i]; c1, m, c2 = role.get(i) or (blossom(f, 0.0, 0.5), seg_point(f, 0.5), blossom(f, 0.5, 1.0))
            soft += [(c1, None), (m, "qcurve"), (c2, None)]
        elif len(segs[i]) == 3:
            soft.append((trimmed[i][1], None))
    return sharp_points(segs, keep, list(parts.values()), (flags, tau)), soft, (flags, tau)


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
    """A glyph of a master: its record, contours and components. Kept, because one glyph is asked for many times."""
    kept = gs.__dict__.setdefault("_round_axis_read", {})
    if name not in kept: kept[name] = read_file(gs, name)
    return kept[name]

def read_file(gs, name):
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
    """Corners to round in every glyph, and the corners of counters, which are rounded only where the counter is small."""
    gs = GlyphSet(ufo + "/glyphs"); out, holes = {}, {}; width = stem(gs)
    for n in names or gs.keys():
        segs = [to_segments(c) for c in read(gs, n)[1]]
        if segs:
            found = find_corners(segs)
            out[n] = [(keep, stop, parts, find_arms(s, keep) if n in ARMS and keep and all(len(x) == 2 for x in s) else (),
                       not keep and bool(s) and is_dot(segs, k, width)) for k, ((keep, stop, parts, _), s) in enumerate(zip(found, segs))]
            if any(f[3] for f in found): holes[n] = {k: f[3] for k, f in enumerate(found) if f[3]}
    return out, holes

def stem(gs):
    c = read(gs, STEM_GLYPH)[1][0]
    return abs(c[-1][0][0] - c[0][0][0])

def smaller(g, contours, f, low=False):
    """Scale a mark towards its top (a low quote: towards the baseline); the space on both sides stays, so the advance shrinks with it."""
    xs = [xy[0] for c in contours for xy, _ in c]; ys = [xy[1] for c in contours for xy, _ in c]; x0 = min(xs)
    top = 0 if low else min(ys) + (max(ys) - min(ys)) * QUOTE_ANCHOR
    g = copy.copy(g); g.width = round(g.width - (max(xs) - x0) * (1 - f))
    return g, [[((x0 + (x - x0) * f, top + (y - top) * f), typ) for (x, y), typ in c] for c in contours]

def counters(contours):
    """Counters that no contour draws: the space left between overlapping shapes (д, A, 4). Each is a list of
    corners (point, direction to the side before, its length, direction to the side after, its length),
    counter-clockwise from the lower left one; the counters run from left to right."""
    import pyclipper
    polys = [flatten(to_segments(c)) for c in contours if len(c) > 2]
    if len(polys) < 2: return []
    pc = pyclipper.Pyclipper(); pc.AddPaths(pyclipper.scale_to_clipper(polys), pyclipper.PT_SUBJECT, True)
    ink = 1 if sum(area(q) for q in polys) > 0 else -1; drawn = [abs(area(q)) for q in polys if area(q) * ink < 0]; out = []
    for h in pyclipper.scale_from_clipper(pc.Execute(pyclipper.CT_UNION, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO)):
        h = [tuple(q) for q in h]
        if area(h) > 0 or any(abs(d - abs(area(h))) < 0.02 * abs(area(h)) + 4 for d in drawn): continue    # ink, or a drawn hole
        h = [q for k, q in enumerate(h) if dist(q, h[k - 1]) > 6][::-1]                # now counter-clockwise
        if len(h) < 3: continue
        m = len(h); at = [k for k in range(m) if abs(turn(sub(h[k], h[k - 1]), sub(h[(k + 1) % m], h[k]))) >= CORNER]
        if len(at) < 3: continue
        first = min(range(len(at)), key=lambda j: h[at[j]][0] + h[at[j]][1]); at = at[first:] + at[:first]; found = []
        for j, k in enumerate(at):
            P = h[k]; before, after = h[at[j - 1]], h[at[(j + 1) % len(at)]]
            u, v = sub(h[k - 1], P), sub(h[(k + 1) % m], P)
            found.append((P, (u[0] / math.hypot(*u), u[1] / math.hypot(*u)), dist(P, before), (v[0] / math.hypot(*v), v[1] / math.hypot(*v)), dist(P, after)))
        out.append(found)
    return sorted(out, key=lambda c: (min(q[0][0] for q in c), min(q[0][1] for q in c)))

def fillets(contours, want, stem_width, rounded):
    """For every corner of the counters between shapes, a patch that rounds it, and the same patch with no size for
    the sharp drawing. A counter larger than HOLE stems keeps its corners, and so does a corner that the round
    drawing no longer has. None if this master has other counters."""
    got = counters(contours); still = [q[0] for c in counters(rounded) for q in c]
    if [len(c) for c in got] != list(want): return None
    sign = 1 if sum(area(flatten(to_segments(c))) for c in contours) > 0 else -1; flat, soft = [], []
    for c in got:
        xs = [q[0][0] for q in c]; ys = [q[0][1] for q in c]; size = min(max(xs) - min(xs), max(ys) - min(ys))
        small = min(1.0, max(0.0, (HOLE[1] * stem_width - size) / ((HOLE[1] - HOLE[0]) * stem_width)))
        for P, u, lu, v, lv in c:
            t = HOLE_ROUND * small * min(lu, lv) / 2 if any(dist(P, q) < 2 for q in still) else 0
            A, B = (P[0] + u[0] * t, P[1] + u[1] * t), (P[0] + v[0] * t, P[1] + v[1] * t)
            if ((A[0] - P[0]) * (B[1] - P[1]) - (A[1] - P[1]) * (B[0] - P[0])) * sign < 0: A, B = B, A      # drawn the way the letter is
            flat.append([(P, "line"), (P, None), (P, "qcurve"), (P, "line")]); soft.append([(A, "line"), (P, None), (B, "qcurve"), (P, "line")])
    return flat, soft

def drop(layer, n):
    """Delete a glyph; a run that stopped half way may have left its name without its file."""
    try: layer.deleteGlyph(n)
    except Exception: layer.contents.pop(n, None)

def gap_nn(gs):
    """The gap between two n."""
    g, c, _ = read(gs, "n"); xs = [xy[0] for q in c for xy, _ in q]
    return g.width - max(xs) + min(xs)

def move_points(contour, f):
    """Move every point with f. A curve that only got a point more (SPLITS) is moved as the one curve it was and split again:
    its three points, each moved alone, would show every bend of f as a lump."""
    out = [(f(xy), typ) for xy, typ in contour]; n = len(contour)
    for i in range(n if n > 4 else 0):
        (a, ta), (c1, t1), (m, tm), (c2, t2), (b, tb) = (contour[(i + k) % n] for k in range(5))
        if None in (ta, tm, tb) or t1 is not None or t2 is not None: continue
        c = (2 * c1[0] - a[0], 2 * c1[1] - a[1])
        if dist(c, (2 * c2[0] - b[0], 2 * c2[1] - b[1])) > 0.05 or dist(m, lerp(c1, c2, 0.5)) > 0.05 or dist(a, b) < 0.5: continue
        fa, fc, fb = f(a), f(c), f(b); d1, d2 = lerp(fa, fc, 0.5), lerp(fc, fb, 0.5)
        out[(i + 1) % n] = (d1, None); out[(i + 2) % n] = (lerp(d1, d2, 0.5), tm); out[(i + 3) % n] = (d2, None)
    return out

def bowl_in(sharp, soft, side):
    """Narrow the bowl of a letter like я as far as rounding shortened its leg, so the bowl does not overhang it.
    The bowl is scaled towards the stem. The change grows smoothly from the foot of the letter to the counter, so the top
    of the leg moves with the bowl: a change over the bar alone left a wave in the side and bared a corner of the leg."""
    areas = [area(flatten(to_segments(c))) for c in sharp]; ink = 1 if sum(areas) > 0 else -1
    holes = [c for c, v in zip(sharp, areas) if v * ink < 0]
    if not holes: return soft
    hole = max(holes, key=lambda c: abs(area(flatten(to_segments(c)))))
    hx = [xy[0] for xy, _ in hole]; hy = [xy[1] for xy, _ in hole]; top = max(xy[1] for c in sharp for xy, _ in c)
    y1 = min(hy); y0 = y1 - (top - max(hy)); stem_x = max(hx) if side < 0 else min(hx)
    def reach(cs, low):
        xs = [side * q[0] for c in cs for q in flatten(to_segments(c)) if (q[1] < y0) == low and (low or q[1] > y1)]
        return max(xs) if xs else None
    leg0, leg1, bowl = reach(sharp, True), reach(soft, True), reach(soft, False)
    if None in (leg0, leg1, bowl) or leg0 - leg1 <= 0 or bowl - side * stem_x <= 0: return soft
    s = min(0.5, BOWL * (leg0 - leg1) / (bowl - side * stem_x)); foot = min(xy[1] for c in sharp for xy, _ in c)
    def move(x, y):
        if side * (x - stem_x) <= 0 or y <= foot: return x
        t = min(1.0, (y - foot) / (y1 - foot)); return x + (stem_x - x) * s * t * t * (3 - 2 * t)
    return [move_points(c, lambda q: (move(q[0], q[1]), q[1])) for c in soft]

def arm_out(sharp, soft, stem_width, share, only=None):
    """Stretch the arm of r or k away from its stem by a share of its length. Returns the outline and how much
    further right it reaches."""
    edge = min(xy[0] for c in sharp for xy, _ in c) + stem_width
    reach = lambda cs: max(q[0] for c in cs for q in flatten(to_segments(c)))
    part = [c for i, c in enumerate(soft) if only in (None, i)]; far = reach(part)
    if far <= edge or share <= 0: return soft, 0
    out = [move_points(c, lambda q: (q[0] + max(0.0, q[0] - edge) * share, q[1])) if only in (None, i) else c for i, c in enumerate(soft)]
    return out, max(0, round(reach(out) - reach(soft)))

def span(contours, lean=0.0):
    """Width of a drawing, measured along the slant."""
    xs = [q[0] - lean * q[1] for c in contours for q in flatten(to_segments(c))]
    return max(xs) - min(xs)

def x_out(contours, out, even=0.0, lean=0.0):
    """Lay the two strokes of x flatter, each about its own middle, so that both ends are out units further from it, and
    keep their thickness. With even, each stroke also goes that share of the way to the mean thickness of the two, and
    its two halves, which the drawing shifts against each other where the strokes cross, move that share of the way into
    one line (a step of one unit stays, so no two points fall together).
    A stroke is a contour of straight lines from the foot to the top of the letter; any other contour stays."""
    pts = [(xy[0] - lean * xy[1], xy[1]) for c in contours for xy, _ in c]
    lo, hi = min(q[1] for q in pts), max(q[1] for q in pts); shift = 2 * out / (hi - lo)
    strokes = {}
    for i, c in enumerate(contours):
        q = [(xy[0] - lean * xy[1], xy[1]) for xy, _ in c]; ys = [v[1] for v in q]
        ends = [sorted(v[0] for v in q if abs(v[1] - y) < 0.5) for y in (min(ys), max(ys))]
        if any(typ != "line" for _, typ in c) or min(ys) > lo + 5 or max(ys) < hi - 5 or min(len(e) for e in ends) != 2: continue
        xb, xt = sum(ends[0]) / 2, sum(ends[1]) / 2; k = (xt - xb) / (max(ys) - min(ys))
        strokes[i] = (q, xb, xt, k, min(ys), max(ys), (ends[0][1] - ends[0][0] + ends[1][1] - ends[1][0]) / 2 / math.sqrt(1 + k * k))
    mean = sum(v[-1] for v in strokes.values()) / len(strokes) if strokes else 0
    res = []
    for i, c in enumerate(contours):
        if i not in strokes: res.append(c); continue
        q, xb, xt, k, y0, y1, thick = strokes[i]; k2 = k + math.copysign(shift, k)
        f = math.sqrt((1 + k2 * k2) / (1 + k * k)) * (1 + even * (mean / thick - 1)); ym = (y0 + y1) / 2
        off = [x - xb - (y - y0) * k for x, y in q]            # every point, measured from the middle line of the stroke
        for side in (-1, 1):
            foot, top = ([o for o, v in zip(off, q) if abs(v[1] - y) < 0.5 and o * side > 0] for y in (y0, y1))
            mid = [j for j, v in enumerate(q) if y0 + 0.5 < v[1] < y1 - 0.5 and off[j] * side > 0]
            if len(foot) != 1 or len(top) != 1 or len(mid) != 2: continue
            step = abs(off[mid[0]] - off[mid[1]]); share = min(even, 1 - 1 / step) if step > 1 else 0.0
            for j in mid: off[j] += share * (foot[0] + (top[0] - foot[0]) * (q[j][1] - y0) / (y1 - y0) - off[j])
        res.append([(((xb + xt) / 2 + (y - ym) * k2 + o * f + lean * y, y), typ) for (x, y), o, (_, typ) in zip(q, off, c)])
    return res

def kind(gs, n, g):
    """Unicode category of a glyph; an alternate such as ka.bgr takes it from its base glyph."""
    u = g.unicodes if getattr(g, "unicodes", None) else getattr(read(gs, n.split(".")[0])[0], "unicodes", None) if "." in n and n.split(".")[0] in gs else None
    return unicodedata.category(chr(u[0])) if u else ""

def moved(g, left, right):
    """A copy of the glyph record with a narrower advance and its anchors shifted with the outline."""
    g = copy.copy(g); g.width = round(g.width - left - right)
    if getattr(g, "anchors", None): g.anchors = [{**a, "x": a["x"] - left} for a in g.anchors]
    return g

def trims(sharp, soft, share, lean=0.0):
    """Side room that rounding opened: how far the round outline stops short of the sharp one, left and right.
    Measured along the slant: in an italic master the widest point of an upright side is its top corner, and
    rounding that corner opens no room for the foot below it (Д, Ц, Щ ran into the next letter)."""
    xs = [xy[0] - lean * xy[1] for c in sharp for xy, _ in c]; xr = [xy[0] - lean * xy[1] for c in soft for xy, _ in c]
    return round(share * max(0, min(xr) - min(xs))), round(share * max(0, max(xs) - max(xr)))

def build_master(job):
    src, dst, corners, names, bars, *most = job
    share, broken = None, set()                            # of the change to thicker bars, for a master that nobody drew
    if isinstance(src, tuple): src, share, broken = mix(*src, names, bars)
    gs = GlyphSet(src + "/glyphs"); width = stem(gs); radius = width * RADIUS; lean = SLANT if "slnt-10" in src else 0.0
    letter = bowls(read(gs, BAR_GLYPH)[1], lean)
    # the masters of the fine-tuning axes only hold a difference to the default master, so they follow it
    k = share if share is not None else bars["k0"] if "Parametric Axes" in src or not letter else bar_factor(letter, bars)
    over = OVERSHOOT * max(0.0, -min(xy[1] for c in read(gs, "o")[1] for xy, typ in c if typ))
    heavy = min(1.0, max(0.0, (width / UPM - QUOTE_FROM) / (QUOTE_FULL - QUOTE_FROM)))
    quote = 1 - (1 - QUOTE) * heavy
    closer = min(1.0, max(0.0, (width / UPM - TRIM_FROM) / (QUOTE_FULL - TRIM_FROM)))
    flat = heavy                                           # how much of the x rule a master gets: a master between two others gets their mean,
    if os.path.basename(src) in BETWEEN:                   # or the difference would add to every style beside it (x at opsz 144, weight 700, width 25
        found = [glob.glob(os.path.join(os.path.dirname(os.path.dirname(src)), "**", m), recursive=True) for m in BETWEEN[os.path.basename(src)]]   # was 93% of sharp, 86% elsewhere)
        if all(found): flat = sum(min(1.0, max(0.0, (stem(GlyphSet(f[0] + "/glyphs")) / UPM - QUOTE_FROM) / (QUOTE_FULL - QUOTE_FROM))) for f in found) / len(found)
    changes = lambda n: n in QUOTES and quote < 0.995 or n in bars["holes"] or n in bars["fillets"] or n in bars["delta"] or n in bars["waist"] or any(keep or dot for keep, *_, dot in corners.get(n, ()))
    r, w = UFOReader(src), UFOWriter(dst, formatVersion=3)
    info = Glyph(); r.readInfo(info); w.writeInfo(info)
    w.writeGroups(r.readGroups()); w.writeKerning(r.readKerning()); w.writeLib(r.readLib())
    base = w.getGlyphSet(); soft = w.getGlyphSet(LAYER, defaultLayer=False)
    wanted = set(names or gs.keys())                       # unchanged files are left alone
    for n in set(base.keys()) - wanted: drop(base, n)
    for n in set(soft.keys()): drop(soft, n)       # which accented letters belong here is only known below
    done, cut, odd, held = {}, {}, [], []
    for n in sorted(wanted):
        g, contours, comps = read(gs, n)
        if not changes(n):
            done[n] = (g, contours, comps, None); continue
        caps = kind(gs, n, g) in BAR_KINDS and n not in NO_CAPS
        thick = thicker_bars(n, contours, bars, k, lean)
        plan = corners.get(n) or [((), (), (), (), False)] * len(contours)
        def rounded(thick):
            a, b = [], []
            for ci, (c, c2, (keep, stop, parts, arms, dot)) in enumerate(zip(contours, thick, plan)):
                s, q = c, c2
                if keep:
                    segs = to_segments(c2)
                    if n in JOINS and JOIN * heavy: segs = unjog(segs, JOIN * heavy * width)
                    rest = [xy for o, c3 in enumerate(thick) if o != ci for xy, _ in c3]
                    _, q, split = round_contour(thicken(segs, arms, ARM * width, K_OUT * heavy if n in K_OUTS else 0.0) if arms else segs, keep, stop, parts, radius, over, rest, caps)
                    s = sharp_points(to_segments(c), keep, parts, split)
                if dot: q = round_dot(c2)
                inner = bars["holes"].get(n, {}).get(ci)
                if inner and not keep:                         # a small counter loses its corners
                    nodes = [i for i, _ in inner]; curves = [p for _, p in inner]; xs = [xy[0] for xy, _ in c2]; ys = [xy[1] for xy, _ in c2]
                    size = min(max(xs) - min(xs), max(ys) - min(ys))
                    small = min(1.0, max(0.0, (HOLE[1] * width - size) / ((HOLE[1] - HOLE[0]) * width)))
                    rest = tuple(i for i in stop if i not in nodes)
                    _, q, split = round_contour(to_segments(c2), nodes, rest, curves, max(1.0, HOLE_ROUND * small * size / 2))
                    s = sharp_points(to_segments(c), nodes, curves, split)
                a.append(s); b.append(q)
            return a, b
        a, b = rounded(thick)
        if n in X_OUTS and (X_OUT or X_EVEN) * flat and not comps:    # round once to see what rounding takes, then again with flatter strokes
            lost = max(0.0, span(thick, lean) - span(rounded(x_out(thick, 0.0, X_EVEN * flat, lean))[1], lean))
            a, b = rounded(x_out(thick, X_OUT * flat * lost / 2, X_EVEN * flat, lean))
        if n in bars["fillets"]:
            patches = fillets(thick, bars["fillets"][n], width, b)
            if patches is None:            # this master has no such counter: the patches stay, with no size
                odd.append(n); spot = [[(b[0][0][0], t) for t in ("line", None, "qcurve", "line")] for _ in range(sum(bars["fillets"][n]))]; patches = (spot, spot)
            a = a + patches[0]; b = b + patches[1]
        wider = 0
        if n in ARMS_OUT and ARM_OUT and not comps: b, wider = arm_out(thick, b, width, ARM_OUT * ARMS_OUT[n][0] * heavy, ARMS_OUT[n][1])
        if n in BOWLS and BOWL and len(a) > 1 and not comps: b = bowl_in(thick, b, BOWLS[n])
        g2 = g
        if n in QUOTES and quote < 0.995 and not comps: g2, b = smaller(g, b, quote, n in LOW_QUOTES)
        elif n in STOPS and STOP_TRIM and b and not comps:
            left = round(STOP_TRIM * max(0, min(xy[0] for c in b for xy, _ in c)))
            if left: cut[n] = [left, 0]
        elif closer > 0.005 and a and not comps and kind(gs, n, g) in TRIM_KINDS:
            left, right = trims(a, b, TRIM * closer, lean)
            if left or right: cut[n] = [left, right]
        if wider: cut[n] = [cut.get(n, [0, 0])[0], cut.get(n, [0, 0])[1] - wider]     # as much wider as its arm is longer; ŕ and ř follow
        if n in QUOTES and n not in LOW_QUOTES and QUOTE_DROP and not comps: b = [[((x, y - QUOTE_DROP), typ) for (x, y), typ in c] for c in b]
        done[n] = (g, a, comps, (g2, b))
    for n, (left, right) in most[0].items() if most else ():      # the limits of a master between two others
        if n in cut: cut[n] = [min(cut[n][0], left), min(cut[n][1], right)]
    for n in set(cut) - set(most[0]) if most else (): cut[n] = [0, 0]
    def follows(n, memo={}):
        """The drawn letter whose side room a glyph made of parts shares (an accented letter, or Х made from X),
        through any number of steps, and which of its parts that letter is. None for two letters in one glyph."""
        if n in memo: return memo[n]
        g, a, comps, _ = done[n] if n in done else (*read(gs, n), None); memo[n] = None
        if a: memo[n] = (n, None) if changes(n) and kind(gs, n, g) in TRIM_KINDS else None
        else:
            found = [(i, follows(c[0][0])) for i, c in enumerate(comps) if c[0][0] in gs]; found = [(i, f[0]) for i, f in found if f]
            if len(found) == 1: memo[n] = (found[0][1], found[0][0])
        return memo[n]
    def letter_of(n, memo={}):
        """The drawing that stands for a glyph in a pair: itself, or the letter it is made from. Punctuation counts too."""
        if n not in memo: memo[n] = None if n not in done else n if done[n][1] else follows(n)[0] if follows(n) else None
        return memo[n]
    def sides(n, memo={}):
        """Advance, and the right and left edge of the round drawing in every band."""
        if n not in memo:
            right, left = {}, {}
            for c in done[n][3][1] if done[n][3] else done[n][1]:
                poly = flatten(to_segments(c))
                for p, q in zip(poly, poly[1:] + poly[:1]):
                    for t in range(int(dist(p, q) // (BAND / 2)) + 1):
                        x, y = lerp(p, q, t / (int(dist(p, q) // (BAND / 2)) + 1)); y = int(y // BAND)
                        right[y] = max(right.get(y, x), x); left[y] = min(left.get(y, x), x)
            memo[n] = ((done[n][3][0] if done[n][3] else done[n][0]).width, right, left)      # a round quote is narrower
        return memo[n]
    def gap(a, b):
        (adv, right, _), (_, _, left) = sides(a), sides(b); best = 9e9
        for y, x in right.items():
            for d in range(-REACH, REACH + 1):
                if y + d in left: best = min(best, math.hypot(max(left[y + d] + adv - x, 0), max(abs(d) - 1, 0) * BAND) if left[y + d] + adv - x > 0 else left[y + d] + adv - x)
        return best
    if cut:                                                # a pair that kerning already tucks together keeps its room
        kerning, groups = r.readKerning(), r.readGroups(); pairs = {}; space = gap_nn(gs)
        tight = all(x in os.path.basename(src) for x in TIGHT_IN)
        for (a0, b0), v in kerning.items():
            for a in groups.get(a0, [a0]):
                for b in groups.get(b0, [b0]):
                    la, lb = letter_of(a), letter_of(b)
                    if la and lb and (cut.get(la, (0, 0))[1] or cut.get(lb, (0, 0))[0]):
                        if tight: v = min(v, bars["tight"].get((a0, b0), 0) * space)
                        rank = (a == a0) + (b == b0); old = pairs.get((la, lb), (-1, 0))
                        if rank >= old[0]: pairs[la, lb] = (rank, min(v, old[1]) if rank == old[0] else v)
        for yi in ("yi", "Yi"):                            # ї has no kerning with most letters, and its dots are near
            for la in cut if yi in done else ():
                pairs.setdefault((la, yi), (0, 0)); pairs.setdefault((yi, la), (0, 0))
        room = CLOSE * space
        for (la, lb), (_, v) in sorted(pairs.items()):
            ra, rb = cut.get(la, [0, 0]), cut.get(lb, [0, 0]); total = ra[1] + rb[0]
            if total <= 0: continue
            short = (CLOSE_DOTS if "yi" in (la.lower(), lb.lower()) else room) - (gap(la, lb) + v - total)
            if short > 0:
                f = max(0.0, 1 - short / total); ra[1] = round(ra[1] * f); rb[0] = round(rb[0] * f); held.append((la, lb))
    def left_out(n): return n in broken or any(left_out(c[0][0]) for c in done[n][2] if c[0][0] in done)
    for n in sorted(wanted):
        g, a, comps, round_ = done[n]; base.writeGlyph(n, g, draw(a, comps))
        if broken and left_out(n): continue                # no round drawing here, so the font uses those around it
        letter, part = (follows(n) or (None, None)) if comps and not a else (None, None)
        if letter:                 # as much narrower as its letter, and the accents move with the outline; written in every master
            left, right = cut.get(letter, (0, 0))
            shifted = [c if i == part else ((c[0][0], (*c[0][1][:4], c[0][1][4] - left, c[0][1][5])), c[1]) for i, c in enumerate(comps)]
            soft.writeGlyph(n, moved(g, left, right), draw([], shifted))
        elif round_ and n in cut:
            left, right = cut[n]
            soft.writeGlyph(n, moved(round_[0], left, right), draw([[((x - left, y), typ) for (x, y), typ in c] for c in round_[1]], comps))
        elif round_: soft.writeGlyph(n, round_[0], draw(round_[1], comps))
    base.writeContents(); soft.writeContents()
    w.writeLayerContents(["public.default", LAYER]); w.close()
    return os.path.basename(src), odd, held, {n: tuple(v) for n, v in cut.items()}
    return dst

def recipe(text):
    """The masters in an entry of CORRECT and how far to go to each: "wght1000*0.5+YOPQ25"."""
    return [(p.split("*")[0], float(p.split("*")[1]) if "*" in p else 1.0) for p in text.split("+")]

def mix(parts, default, dst, names, bars):
    """Write a master that nobody drew: the default master plus the changes of the masters in parts, point by point. That is
    the shape the font shows where their axes are moved at once. Kerning and the rest are those of the first one.
    Returns its path, its share of the change to thicker bars and the letters with a collapsed stroke (COLLAPSE). The share is
    what the masters add up to, but not more than its own B asks for. The thin-stroke axis does not count, or the thicker bars
    would work against it."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst): shutil.rmtree(dst)
    first = GlyphSet(parts[0][0] + "/glyphs"); sets = [(GlyphSet(p + "/glyphs"), f) for p, f in parts]; home = GlyphSet(default + "/glyphs")
    r, w = UFOReader(parts[0][0]), UFOWriter(dst, formatVersion=3)
    info = Glyph(); r.readInfo(info); w.writeInfo(info); w.writeGroups(r.readGroups()); w.writeKerning(r.readKerning()); w.writeLib(r.readLib())
    out = w.getGlyphSet(); shape = lambda v: ([len(c) for c in v[1]], len(v[2]))
    def add(n, sets):
        """The glyph record, contours and parts of one glyph; the first master as it is if the drawings do not match."""
        g, contours, comps = read_file(first, n)
        if n not in home or any(n not in gs for gs, _ in sets): return g, contours, comps
        base = read_file(home, n); got = [(read_file(gs, n), f) for gs, f in sets]
        if any(shape(v) != shape(base) for v, _ in got): return g, contours, comps
        total = lambda x, xs: x + sum((v - x) * f for v, (_, f) in zip(xs, got))
        contours = [[(tuple(total(xy[j], [v[1][i][k][0][j] for v, _ in got]) for j in (0, 1)), typ) for k, (xy, typ) in enumerate(c)] for i, c in enumerate(base[1])]
        comps = [((args[0], tuple(total(x, [v[2][i][0][1][j] for v, _ in got]) for j, x in enumerate(args[1]))), kw) for i, (args, kw) in enumerate(base[2])]
        g.width = total(getattr(base[0], "width", 0), [getattr(v[0], "width", 0) for v, _ in got])
        marks = getattr(base[0], "anchors", None) or []; others = [getattr(v[0], "anchors", None) or [] for v, _ in got]
        if marks and all(len(o) == len(marks) for o in others):
            g.anchors = [{**m, **{x: total(m[x], [o[i][x] for o in others]) for x in "xy"}} for i, m in enumerate(marks)]
        return g, contours, comps
    wide = lambda cs: max(xy[0] for c in cs for xy, _ in c) - min(xy[0] for c in cs for xy, _ in c)
    least = COLLAPSE * wide(add(STEM_GLYPH, sets)[1]) / wide(read_file(home, STEM_GLYPH)[1]) if sum("Parametric Axes" in p for p, _ in parts) > 1 else 0.0
    def collapsed(n, contours):
        was, now = ([area(flatten(to_segments(c))) for c in cs] for cs in (read_file(home, n)[1] if n in home else [], contours))
        ink = 1 if sum(was) > 0 else -1; return any(a * ink > 0 and b * ink < least * a * ink for a, b in zip(was, now))   # strokes, not counters
    broken = set()
    for n in sorted(set(names or first.keys()) | {BAR_GLYPH, STEM_GLYPH, "o", "n"}):   # with the letters that build_master measures
        if n not in first: continue
        g, contours, comps = add(n, sets); out.writeGlyph(n, g, draw(contours, comps))
        if collapsed(n, contours): broken.add(n)
    out.writeContents(); w.writeLayerContents(["public.default"]); w.close()
    def own(contours):
        m = bowls(contours); return bar_factor(m, bars) if m else None
    share = bars["k0"]
    for (p, f), (gs, _) in zip(parts, sets):
        k = None if "Parametric Axes" in p else own(read_file(gs, BAR_GLYPH)[1])
        if k is not None: share += f * (k - bars["k0"])
    k = own(add(BAR_GLYPH, [s for s, (p, _) in zip(sets, parts) if BAR_AXIS not in os.path.basename(p)] or [(home, 1.0)])[1])
    return dst, share if k is None else min(share, k), broken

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
    corners, holes = plan(default, names)
    home = ds.findDefault().location; top = max(a.maximum for a in ds.axes if a.tag == BAR_AXIS); axis = next(a.name for a in ds.axes if a.tag == BAR_AXIS)
    thick = next(s for s in ds.sources if s.location[axis] == top and all(v == home[x] for x, v in s.location.items() if x != axis))
    bars = plan_bars(default, os.path.join(root, thick.filename), names); bars["holes"] = holes
    gs0 = GlyphSet(default + "/glyphs"); bars["fillets"] = {}
    for n in names or gs0.keys():
        c = read(gs0, n)[1]; found = counters(c) if len(c) > 1 else []
        if found and not n.startswith("."): bars["fillets"][n] = [len(x) for x in found]
    print(f"counters between shapes: {len(bars['fillets'])} glyphs ({' '.join(sorted(bars['fillets'])[:40])})")
    print(f"bars: {len(bars['delta'])} glyphs follow {os.path.basename(thick.filename)}; waist raised in {' '.join(sorted(bars['waist']))}")
    print(f"{sum(len(k) for g in corners.values() for k, *_ in g)} corners in {len(corners)} drawn glyphs")
    bars["tight"] = {}
    for u in dict.fromkeys(os.path.join(root, s.filename) for s in ds.sources):
        if TIGHT_FROM in os.path.basename(u) and os.path.exists(os.path.join(u, "kerning.plist")):
            space = gap_nn(GlyphSet(u + "/glyphs"))
            for pair, v in UFOReader(u).readKerning().items(): bars["tight"][pair] = min(bars["tight"].get(pair, 0), v / space)
    os.makedirs(a.out, exist_ok=True); jobs = []
    for s in list(ds.sources):
        name = os.path.basename(s.filename)
        jobs.append((os.path.join(root, s.filename), os.path.join(a.out, name), corners, names, bars))
        s.filename, s.path = name, None
        r = SourceDescriptor(filename=name, layerName=LAYER, name=f"{s.name or name} round", location={**s.location, "ROND": 100})
        s.location = {**s.location, "ROND": 0}; ds.addSource(r)
    # Where axes are moved together the round changes of all of them add up: the long arm of r and the closer spacing of a heavy
    # weight stay although XOPQ thins the stems again, and the cuts at the stroke ends no longer meet, which leaves hooks and
    # notches. A round drawing for such a place, made from its real shape, puts that right
    paths = {os.path.basename(j[0])[len("RobotoFlex_"):-4]: j[0] for j in jobs}; where = {s.filename[len("RobotoFlex_"):-4]: s.location for s in ds.sources if not s.layerName}
    for text in CORRECT:
        parts = recipe(text)
        if any(p not in paths for p, _ in parts): sys.exit(f"CORRECT names a master that does not exist: {text}")
        name = "RobotoFlex_" + text.replace("*", "x").replace("+", "_") + ".ufo"
        jobs.append((([(paths[p], f) for p, f in parts], default, os.path.join(a.out, "mixed", name)), os.path.join(a.out, name), corners, names, bars))
        place = {x: home[x] + sum(f * (where[p][x] - home[x]) for p, f in parts) for x in home}
        ds.addSource(SourceDescriptor(filename=name, layerName=LAYER, name=name[:-4] + " round", location={**place, "ROND": 100}))
    ds.addAxis(AxisDescriptor(tag="ROND", name="ROND", minimum=0, default=0, maximum=100, labelNames={"en": "Roundness"}))
    for i in ds.instances: i.location = {**i.location, "ROND": 0}
    if names: ds.rules, ds.instances = [], []
    with ProcessPoolExecutor(a.jobs) as pool:
        cuts = {}
        for k, (name, odd, held, cut) in enumerate(pool.map(build_master, jobs), 1):
            cuts[name] = cut
            if odd: print(f"  {name}: no such counter in {' '.join(odd)}")
            if held: print(f"  {name}: {len(held)} kerned pairs held apart, such as {' '.join(a + '+' + b for a, b in held[:6])}")
            for n in os.environ.get("ROUND_SHOW", "").split():   # which pairs hold the side room of a letter, and what it gave back
                print(f"  {name}: {n} gives back {cut.get(n)}, held by {' '.join(x + '+' + y for x, y in held if n in (x, y)) or 'no pair'}")
            if k % 10 == 0 or k == len(jobs): print(f"{k}/{len(jobs)} masters", flush=True)
    for name, (light, heavy) in BETWEEN.items():
        job = next((j for j in jobs if isinstance(j[0], str) and os.path.basename(j[0]) == name), None)
        if job and light in cuts and heavy in cuts:
            a0, b0 = cuts[light], cuts[heavy]
            most = {n: tuple((a0.get(n, (0, 0))[i] + b0.get(n, (0, 0))[i]) // 2 for i in (0, 1)) for n in set(a0) | set(b0)}
            build_master((*job, most)); print(f"{name}: held to the mean of {light} and {heavy}")
    if not names:                                          # shared feature code
        fea = os.path.join(root, "1A-drawings", "features", "RobotoFlex.fea")
        with open(fea, encoding="utf-8") as f, open(os.path.join(a.out, os.path.basename(ds.findDefault().filename), "features.fea"), "w", encoding="utf-8", newline="\n") as o: o.write(f.read())
    ds.write(os.path.join(a.out, "Round.designspace"))

if __name__ == "__main__":
    main()
