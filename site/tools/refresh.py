"""Refresh everything on the landing page that comes from the built font.

Reads build/RoboRound-ROND.ttf and writes
  site/assets/webfont.woff2          what the page loads: upright, optical size from 14
  site/assets/webfont-slanted.woff2  the same at full slant, loaded for slanted text
  site/assets/webfont-full.woff2     every slant and optical size, loaded for the two sliders that need it
  site/assets/webfont-all.woff2      every axis, loaded for the fine-tuning sliders
  site/assets/font-data.js    axis ranges and the character list
  site/<Name>-<version>.zip   full font and its licence, for the download button
It also updates the font name, version and counts in site/index.html.
Stops with an error if a web version shapes text differently from the full font.
"""
import json
import re
import sys
import unicodedata
import zipfile
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from statistics import median

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
ASSETS = SITE / "assets"
LICENSE = ROOT / "robo-round" / "OFL.txt"
MAIN = ["wght", "wdth", "opsz", "slnt", "ROND"]
FINE = ["GRAD", "XOPQ", "YOPQ", "XTRA", "YTUC", "YTLC", "YTAS", "YTDE", "YTFI"]
PLAIN = dict.fromkeys(FINE)  # leaves the fine-tuning axes out
# File name, what it leaves out, and the slants and optical sizes to check.
WEB = [
    ("webfont", {**PLAIN, "slnt": 0, "opsz": (14, 144)}, (0,), (14, 144)),
    ("webfont-slanted", {**PLAIN, "slnt": -10, "opsz": (14, 144)}, (-10,), (14, 144)),
    ("webfont-full", PLAIN, (0, -5, -10), (8, 14, 144)),
    ("webfont-all", {}, (0, -10), (8, 144)),
]
FEATURES = {"liga", "ss01", "kern", "mark", "ccmp", "locl"}


@lru_cache
def face(path):
    return hb.Face(hb.Blob.from_file_path(str(path)))


def shape(path, text, axes, lang="uk", **features):
    font = hb.Font(face(path))
    font.set_variations(axes)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = lang
    hb.shape(font, buf, features)
    # Glyph numbers, not names: the web versions carry no names, and keep every glyph in its place.
    return [
        (i.codepoint, p.x_advance, p.x_offset, p.y_offset)
        for i, p in zip(buf.glyph_infos, buf.glyph_positions)
    ]


def check_shaping(full, web, slants, sizes, fine):
    """Compare glyphs and positions (one unit of rounding allowed)."""
    cases = [
        ("її Її ЇЇ ії", "uk", {}),
        ("її", "uk", {"ss01": True}),
        ("їхні її́ за́мок і́ й", "uk", {}),
        ("То Та Уд Р. АТ Ґ", "uk", {}),
        ("To Ta Av P. LT", "en", {}),
        ("fi Şi col·lecció", "ca", {}),
        ("Αυτό Τα Ρω", "el", {}),
    ]
    places = [
        {"wght": w, "wdth": d, "opsz": o, "slnt": s, "ROND": r}
        for w in (100, 400, 1000) for d in (25, 100, 151)
        for o in sizes for s in slants for r in (0, 100)
    ]
    places += [{"wght": w, "ROND": r, tag: end} for tag, ends in fine.items() for end in ends
               for w in (100, 400, 1000) for r in (0, 100)]
    for axes in places:
        for text, lang, feats in cases:
            a, b = (shape(p, text, axes, lang, **feats) for p in (full, web))
            same = [g[0] for g in a] == [g[0] for g in b]
            if not same or any(abs(x - y) > 1 for g, h in zip(a, b) for x, y in zip(g[1:], h[1:])):
                sys.exit(f"{web.stem}: shaping differs for {text!r} at {axes}:\n  {a}\n  {b}")
    return len(places) * len(cases)


def edges(font, gid, step=8):
    """Left and right edge of a glyph in thin horizontal bands."""
    bands, last = {}, [0, 0]

    def line(x, y):
        x0, y0 = last
        n = max(1, int(abs(y - y0) / step * 2))
        for i in range(n + 1):
            px, py = x0 + (x - x0) * i / n, y0 + (y - y0) * i / n
            low, high = bands.get(py // step, (px, px))
            bands[py // step] = min(low, px), max(high, px)
        last[:] = x, y

    def quad(cx, cy, x, y):
        x0, y0 = last
        for i in range(1, 17):
            t = i / 16
            line(*((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in ((x0, cx, x), (y0, cy, y))))

    draw = hb.DrawFuncs()
    draw.set_move_to_func(lambda x, y, _: last.__setitem__(slice(None), (x, y)))
    draw.set_line_to_func(lambda x, y, _: line(x, y))
    draw.set_quadratic_to_func(lambda cx, cy, x, y, _: quad(cx, cy, x, y))
    font.draw_glyph(gid, draw, None)
    return bands


def overlay(path, text):
    """For each letter: its place in the sharp word, and how far to move the round letter so it covers
    the sharp one. Round letters stand closer together, so the two words do not line up by themselves. In em."""
    axes = {"wght": 900, "opsz": 30}  # as .cut in site.css
    sharp, rounded = hb.Font(face(path)), hb.Font(face(path))
    sharp.set_variations({**axes, "ROND": 0})
    rounded.set_variations({**axes, "ROND": 100})
    out, x = [], 0
    for char, (_, advance, _, _) in zip(text, shape(path, text, {**axes, "ROND": 0}), strict=True):
        gid = sharp.get_nominal_glyph(ord(char))
        a, b = edges(sharp, gid), edges(rounded, gid)
        move = median(a[k][side] - b[k][side] for k in a.keys() & b.keys() for side in (0, 1))
        out.append([round(v / face(path).upem, 4) for v in (x, move)])
        x += advance
    return out


def group_of(cp):
    char, name = chr(cp), unicodedata.name(chr(cp), "")
    cat = unicodedata.category(char)
    if cat[0] == "M":
        return "Combining marks"
    if name.startswith("LATIN") and cat[0] == "L":
        return "Latin capitals" if cat == "Lu" else "Latin lowercase"
    if name.startswith("CYRILLIC"):
        return "Cyrillic capitals" if cat == "Lu" else "Cyrillic lowercase"
    if name.startswith("GREEK") and cat[0] == "L":
        return "Greek"
    if cat[0] == "N":
        return "Figures"
    if cat == "Sc":
        return "Currency"
    if cat[0] == "P" or cat in ("Lm", "Sk"):
        return "Punctuation"
    return "Symbols"


def name_of(cp):
    """Unicode name in sentence case, with capital letters kept: Latin capital letter A."""
    name = unicodedata.name(chr(cp), "").capitalize()
    if unicodedata.category(chr(cp)) == "Lu":
        name = re.sub(r"(?<=letter )\w\b", lambda m: m.group().upper(), name)
    return name


ORDER = ["Latin capitals", "Latin lowercase", "Cyrillic capitals", "Cyrillic lowercase", "Greek",
         "Figures", "Punctuation", "Currency", "Symbols", "Combining marks"]


def character_groups(font):
    groups = {name: [] for name in ORDER}
    for cp in sorted(font.getBestCmap()):
        if unicodedata.category(chr(cp))[0] in "CZ":
            continue
        groups[group_of(cp)].append([cp, name_of(cp)])
    return [{"name": n, "chars": c} for n, c in groups.items() if c]


def write_web(source, name, limits, slants, sizes):
    """One web version, checked against the full font. Returns its size and the number of cases checked."""
    font = TTFont(source)
    axes = {a.axisTag: (a.minValue, a.maxValue) for a in font["fvar"].axes}
    if set(axes) != {*MAIN, *FINE}:
        sys.exit(f"The axes changed: {' '.join(axes)}. Update MAIN and FINE, and the sliders on the page")
    glyphs = font.getGlyphOrder()
    if limits:
        font = instancer.instantiateVariableFont(font, limits)
    if font.getGlyphOrder() != glyphs:
        sys.exit(f"{name}: glyphs moved, so they cannot be compared by number")
    present = {r.FeatureTag for t in ("GSUB", "GPOS") for r in font[t].table.FeatureList.FeatureRecord}
    if FEATURES - present:
        sys.exit(f"{name}: missing features {FEATURES - present}")
    font["post"].formatType = 3  # no glyph names
    plain = ROOT / "build" / f"{name}.ttf"
    font.save(plain)
    cases = check_shaping(source, plain, slants, sizes, {tag: axes[tag] for tag in FINE if tag not in limits})
    font = TTFont(plain)
    font.flavor = "woff2"
    target = ASSETS / f"{name}.woff2"
    font.save(target)
    return target.stat().st_size, cases


def write_zip(source, family, slug, target):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(source, f"{slug}/{family.replace(' ', '')}-Variable.ttf")
        z.write(LICENSE, f"{slug}/OFL.txt")


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "RoboRound-ROND.ttf"
    full = TTFont(source)
    names = full["name"]
    family = names.getBestFamilyName()
    version = re.search(r"[\d.]+", names.getDebugName(5)).group()

    ASSETS.mkdir(parents=True, exist_ok=True)
    slug = f"{family.replace(' ', '')}-{version}"
    for old in SITE.glob("*.zip"):
        old.unlink()
    archive = SITE / f"{slug}.zip"
    sizes = {}
    with ProcessPoolExecutor(5) as pool:
        zipped = pool.submit(write_zip, source, family, slug, archive)
        jobs = [(row[0], pool.submit(write_web, source, *row)) for row in WEB]
        for name, job in jobs:
            sizes[name], cases = job.result()
            print(f"{name}.woff2: {sizes[name]:,} bytes, shaping matches in {cases} cases")
        zipped.result()

    groups = character_groups(full)
    axes = {a.axisTag: [a.minValue, a.defaultValue, a.maxValue] for a in full["fvar"].axes}
    words = re.findall(r'data-cut="([^"]+)"', (SITE / "index.html").read_text(encoding="utf-8"))
    words = [w.replace("&amp;", "&") for w in words]
    data = {"name": family, "axes": axes, "groups": groups, "overlay": {w: overlay(source, w) for w in words}}
    (ASSETS / "font-data.js").write_text(
        "// Written by site/tools/refresh.py. Do not edit.\nwindow.FONT = "
        + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8", newline="\n")

    (SITE / "OFL.txt").write_bytes(LICENSE.read_bytes())

    page = SITE / "index.html"
    if page.exists():
        html = page.read_text(encoding="utf-8")
        old = dict(re.findall(r'data-font-(name|version)="([^"]*)"', html))
        html = html.replace(f"{old['name'].replace(' ', '')}-{old['version']}.zip", archive.name)
        html = html.replace(old["name"], family)
        html = html.replace(f'data-font-version="{old["version"]}"', f'data-font-version="{version}"')
        facts = {
            "version": version,
            "characters": str(sum(len(g["chars"]) for g in groups)),
            "zip-size": f"{archive.stat().st_size / 1e6:.1f} MB",
            "web-size": f"{sizes['webfont'] / 1e6:.2f} MB",
            "slanted-size": f"{sizes['webfont-slanted'] / 1e6:.2f} MB",
            "full-size": f"{sizes['webfont-full'] / 1e6:.2f} MB",
            "all-size": f"{sizes['webfont-all'] / 1e6:.2f} MB",
        }
        for key, value in facts.items():
            html = re.sub(rf'(<span data-fact="{key}">)[^<]*', rf"\g<1>{value}", html)
        page.write_text(html, encoding="utf-8", newline="\n")

    print(f"{family} {version}: download {archive.stat().st_size / 1e6:.2f} MB, "
          f"{sum(len(g['chars']) for g in groups)} characters")


if __name__ == "__main__":
    main()
