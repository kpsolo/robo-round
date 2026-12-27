"""Check Ukrainian spacing and stress marks in a built font.

    python tools/check_ukrainian.py BUILD.ttf [OLDER.ttf]

- "її" is one glyph: two dots and a wider merged one between them, evenly spaced; ss01 or liga=0 gives two ї; a stress mark keeps them apart.
- Four-dot "її": the gap between the two letters must clearly beat the gap inside ї.
- Stress marks must sit over their own letter, clear of it, and і must lose its dot.
- With OLDER.ttf: every Ukrainian letter pair without ї must be spaced as before.
"""
import sys
import uharfbuzz as hb

LOCATIONS = [{}, {"wght": 100}, {"wght": 700}, {"wght": 1000}, {"wdth": 25}, {"wdth": 151}, {"opsz": 144}, {"opsz": 8, "wght": 323, "wdth": 112, "YTLC": 502},
             {"opsz": 8, "wght": 1000}, {"wght": 1000, "wdth": 25}, {"wght": 550, "wdth": 75}, {"YTLC": 570}, {"YTLC": 416}, {"XTRA": 603}, {"XTRA": 323}, {"XOPQ": 175}]
# This master has no kerning of its own and a wider ї, so її stays tight there.
KNOWN = [{"XOPQ": 175}]
LETTERS = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
STRESSED = "аеєиіїоуюяАЕЄИІЇОУЮЯ"

class Font:
    def __init__(self, path): self.f = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    def at(self, loc, rond): self.f.set_variations({**loc, "ROND": rond}); return self
    def shape(self, text, **features):
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); b.language = "uk"; hb.shape(self.f, b, features); x = 0; out = []
        for i, p in zip(b.glyph_infos, b.glyph_positions):
            pts = []; cur = [(0, 0)]
            class Pen:
                def moveTo(s, a): pts.append([a])
                def lineTo(s, a): pts[-1].append(a)
                def qCurveTo(s, *a):
                    q, (c, e) = pts[-1][-1], a[-2:]
                    pts[-1] += [tuple((1-t)**2*q[k] + 2*t*(1-t)*c[k] + t*t*e[k] for k in (0, 1)) for t in (.25, .5, .75, 1)]
                def curveTo(s, *a): pts[-1].append(a[-1])
                def closePath(s): pass
                endPath = closePath
            self.f.draw_glyph_with_pen(i.codepoint, Pen())
            boxes = [(min(q[0] for q in c) + x + p.x_offset, min(q[1] for q in c) + p.y_offset, max(q[0] for q in c) + x + p.x_offset, max(q[1] for q in c) + p.y_offset) for c in pts if len(c) > 1]
            out.append((self.f.glyph_to_string(i.codepoint), p.x_advance, boxes)); x += p.x_advance
        return out

def top_dots(boxes): return sorted(sorted(boxes, key=lambda b: -b[1])[:2])

def joined(f):
    out = []; names = lambda t, **k: [g[0] for g in f.shape(t, **k)]; pair = ["yi", "yi"]
    for text, features, want in (("її", {}, ["yi_yi"]), ("її", {"ss01": True}, pair), ("її", {"liga": False}, pair), ("ЇЇ", {}, ["Yi", "Yi"]),
                                 ("Її", {}, ["Yi", "yi"]), ("ії", {}, ["iukran", "yi"]), ("її\u0301", {}, pair + ["acutecomb"])):
        if names(text, **features) != want: out.append(f"{text} {features or ''} gives {names(text, **features)}")
    if out: return out
    (_, adv, boxes), = f.shape("її"); dots = sorted(sorted(boxes, key=lambda b: -b[1])[:3]); stems = sorted(sorted(boxes, key=lambda b: b[1])[:2])
    one = f.shape("ї")[0]; gaps = [b[0] - a[2] for a, b in zip(dots, dots[1:])]
    side, middle = dots[0][2] - dots[0][0], dots[1][2] - dots[1][0]
    if middle < 1.2 * side: out.append(f"joined її middle {middle:.0f} not wider than dot {side:.0f}")
    if len(boxes) != 5: out.append(f"joined її has {len(boxes)} parts")
    if abs(gaps[0] - gaps[1]) > 4 or min(gaps) < 20: out.append(f"joined її dot gaps {gaps[0]:.0f} {gaps[1]:.0f}")
    if abs(adv - 2 * one[1]) > 2 or abs(stems[1][0] - stems[0][0] - one[1]) > 3: out.append("joined її is not spaced like ії")
    for t in ("аїї", "їїх", "“її", "її”"):                   # same kerning as a single ї
        k = lambda s: sum(g[1] for g in f.shape(s)) - sum(g[1] for g in f.shape(s, kern=False))
        if abs(k(t) - k(t.replace("її", "ї"))) > 1: out.append(f"{t} kerned differently")
    return out

def main():
    new = Font(sys.argv[1]); old = Font(sys.argv[2]) if len(sys.argv) > 2 else None; bad = 0
    for loc in LOCATIONS:
        for rond in (0, 100):
            new.at(loc, rond); fails = []
            a, b = new.shape("її", ss01=True); da, dc = top_dots(a[2]), top_dots(b[2])
            inner, outer, dot = da[1][0] - da[0][2], dc[0][0] - da[1][2], da[0][2] - da[0][0]
            if outer < inner + 0.15 * dot: fails.append(f"її inner {inner:.0f} outer {outer:.0f}")
            fails += joined(new)
            for c in STRESSED:
                g = new.shape(c + "\u0301"); mark = [q for n in g[1:] for q in n[2]]; base = g[0][2]
                if len(g) != 2 or not mark: fails.append(f"{c} not shaped as letter + mark"); continue
                bl, br, top = min(q[0] for q in base), max(q[2] for q in base), max(q[3] for q in base)
                centre = (min(q[0] for q in mark) + max(q[2] for q in mark)) / 2; gap = min(q[1] for q in mark) - top
                if not bl - 60 <= centre <= br + 60: fails.append(f"{c}́ off centre")
                if gap < 15: fails.append(f"{c}́ gap {gap:.0f}")
                if c == "і" and (g[0][0] != "idotless"): fails.append("і keeps its dot")
            if old:
                old.at(loc, rond)
                diff = [x + y for x in LETTERS for y in LETTERS if not {x, y} & {"ї"} and [n[:2] for n in new.shape(x + y)] != [n[:2] for n in old.shape(x + y)]]
                if diff: fails.append(f"{len(diff)} other pairs changed: {diff[:5]}")
            known = loc in KNOWN and all(f.startswith("її") for f in fails)
            bad += bool(fails) and not known; print("ok   " if not fails else "known" if known else "FAIL ", {**loc, "ROND": rond}, f"її inner {inner:.0f} outer {outer:.0f}", "; ".join(fails))
    print("all good" if not bad else f"{bad} locations with problems"); sys.exit(bool(bad))

if __name__ == "__main__":
    main()
