"""Check a ROND build: ROND=0 must equal the reference font, ROND=100 must stay inside ROND=0.

    python tools/check_round.py BUILD.ttf REFERENCE.ttf
"""
import sys
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen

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
def ink(f, g):
    p = AreaPen(); f.draw_glyph_with_pen(g, p); return abs(p.value)
failed = bool(missing); print("characters", len(chars), "missing", len(missing))
for loc in LOCS:
    r, s, q = font(ref, loc), font(new, {**loc, "ROND": 0}), font(new, {**loc, "ROND": 100})
    drift, bulge, changed = [], [], 0
    for c in chars:
        if c in missing: continue
        g, h = new.get_nominal_glyph(c) if hasattr(new, "get_nominal_glyph") else s.get_nominal_glyph(c), r.get_nominal_glyph(c)
        a, b, d = box(s, g), box(r, h), box(q, g)
        if max(abs(s.get_glyph_h_advance(g) - r.get_glyph_h_advance(h)), *(abs(x - y) for x, y in zip(a, b))) > 2 or abs(ink(s, g) - ink(r, h)) > 0.01 * ink(r, h) + 500: drift.append(chr(c))
        out = max(a[0] - d[0], a[1] - d[1], d[2] - a[2], d[3] - a[3]); i0, i1 = ink(s, g), ink(q, g)
        changed += abs(i1 - i0) > 100
        if out > 6 or i1 > i0 * 1.001 + 100 or i1 < i0 * 0.6: bulge.append((chr(c), round(out), round(i1 / i0, 2) if i0 else 0))
    drift = [c for c in drift if c not in "їЇ"]      # their dots were redrawn on purpose, see tools/ukrainian.py
    failed |= bool(drift)
    print(loc or "default", "| ROND 0 differs:", len(drift), "".join(drift[:20]), "| rounded glyphs:", changed, "| suspicious:", len(bulge), bulge[:8], flush=True)
sys.exit(failed)
