"""Check a ROND build: ROND=0 must equal the reference font, ROND=100 must stay close to ROND=0.

The round drawing may pass the sharp one only as far as round_axis.py lets a stroke end pass a line
(OVERSHOOT of the overshoot of "o"), and may gain ink only from thicker bars (INK).

    python tools/check_round.py BUILD.ttf REFERENCE.ttf
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from round_axis import OVERSHOOT, QUOTE, QUOTE_DROP, STOP_TRIM
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen

SMALLER = "’‘”“ʼ‚„"              # drawn smaller in heavy round styles on purpose (QUOTE in round_axis.py)
LOWERED = "’‘”“ʼ"                # ... and standing lower (QUOTE_DROP)
MOVED = ",.;:…\u037e"                # ... and standing nearer to the letter before them (STOP_TRIM)
REPAIRED = "ǺẤẮẾỐ"             # their accent started at another corner in some masters of the original
INK = 1.12                     # thicker bars and longer stroke ends add at most this much ink

def face(p): return hb.Face(hb.Blob.from_file_path(p))
new, ref = face(sys.argv[1]), face(sys.argv[2])
chars = sorted(set(ref.unicodes)); missing = set(chars) - set(new.unicodes)
LOCS = [{}, {"wght": 100}, {"wght": 1000}, {"wdth": 25}, {"wdth": 151}, {"opsz": 8, "wght": 323, "wdth": 112, "YTLC": 502},
        {"opsz": 144, "wght": 1000, "wdth": 151}, {"opsz": 144, "wght": 100, "wdth": 25}, {"slnt": -10, "wght": 700}, {"GRAD": 150}, {"XTRA": 603}, {"XOPQ": 27}]
def font(f, loc):
    x = hb.Font(f); x.set_variations(loc); return x
def box(f, g):
    e = f.get_glyph_extents(g)
    return (e.x_bearing, e.y_bearing + e.height, e.x_bearing + e.width, e.y_bearing)
def shape(f, g):
    """The box of the drawn shape. The box above also holds the control points, and those move when a curve gets a point more
    (round_axis.py, SPLITS), so it cannot say whether the sharp design still equals the original."""
    p = BoundsPen(None); f.draw_glyph_with_pen(g, p)
    return p.bounds or (0, 0, 0, 0)
def ink(f, g):
    p = AreaPen(); f.draw_glyph_with_pen(g, p); return abs(p.value)
failed = bool(missing); print("characters", len(chars), "missing", len(missing))
for loc in LOCS:
    r, s, q = font(ref, loc), font(new, {**loc, "ROND": 0}), font(new, {**loc, "ROND": 100})
    drift, bulge, changed = [], [], 0
    reach = OVERSHOOT * max(0, -box(q, q.get_nominal_glyph(ord("o")))[1]) + 3      # how far a stroke end may pass a line
    for c in chars:
        if c in missing: continue
        g, h = new.get_nominal_glyph(c) if hasattr(new, "get_nominal_glyph") else s.get_nominal_glyph(c), r.get_nominal_glyph(c)
        a, b, d = box(s, g), box(r, h), box(q, g)
        if max(abs(s.get_glyph_h_advance(g) - r.get_glyph_h_advance(h)), *(abs(x - y) for x, y in zip(shape(s, g), shape(r, h)))) > 2 or abs(ink(s, g) - ink(r, h)) > 0.01 * ink(r, h) + 500: drift.append(chr(c))
        out = max(a[0] - d[0], a[1] - d[1], d[2] - a[2], d[3] - a[3]); i0, i1 = ink(s, g), ink(q, g)
        changed += abs(i1 - i0) > 100
        if out > max(6, reach) + (QUOTE_DROP if chr(c) in LOWERED else STOP_TRIM * max(0, a[0]) + 60 if chr(c) in MOVED else 0) or i1 > i0 * INK + 100 or i1 < i0 * (QUOTE ** 2 - 0.04 if chr(c) in SMALLER else 0.6): bulge.append((chr(c), round(out), round(i1 / i0, 2) if i0 else 0))
    # їЇ: their dots were redrawn on purpose (tools/ukrainian.py). REPAIRED: letters with the stacked acute accent, which is
    # twisted in the original between the light small-size masters and their neighbours (tools/fix_start_points.py)
    drift = [c for c in drift if c not in "їЇ" + REPAIRED]
    failed |= bool(drift)
    print(loc or "default", "| ROND 0 differs:", len(drift), "".join(drift[:20]), "| rounded glyphs:", changed, "| suspicious:", len(bulge), bulge[:8], flush=True)
sys.exit(failed)
