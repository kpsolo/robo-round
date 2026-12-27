"""Refresh everything on the landing page that comes from the built font.

Reads build/RoundSans-ROND.ttf and writes
  site/assets/webfont.woff2   smaller web version (fine-tuning axes removed)
  site/assets/font-data.js    axis ranges and the character list
  site/<Name>-<version>.zip   full font and its licence, for the download button
It also updates the font name, version and counts in site/index.html.
Stops with an error if the web version shapes text differently from the full font.
"""
import json
import re
import sys
import unicodedata
import zipfile
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
ASSETS = SITE / "assets"
KEEP = ["wght", "wdth", "opsz", "slnt", "ROND"]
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
    return [
        (font.glyph_to_string(i.codepoint), p.x_advance, p.x_offset, p.y_offset)
        for i, p in zip(buf.glyph_infos, buf.glyph_positions)
    ]


def check_shaping(full, web):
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
        {"wght": w, "wdth": d, "opsz": o, "ROND": r}
        for w in (100, 400, 1000) for d in (25, 100, 151)
        for o in (14, 144) for r in (0, 100)
    ]
    for axes in places:
        for text, lang, feats in cases:
            a, b = (shape(p, text, axes, lang, **feats) for p in (full, web))
            same = [g[0] for g in a] == [g[0] for g in b]
            if not same or any(abs(x - y) > 1 for g, h in zip(a, b) for x, y in zip(g[1:], h[1:])):
                sys.exit(f"Shaping differs for {text!r} at {axes}:\n  {a}\n  {b}")
    print(f"shaping matches in {len(places) * len(cases)} cases")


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


def write_woff2(plain, target):
    font = TTFont(plain)
    font.flavor = "woff2"
    font.save(target)


def write_zip(source, family, slug, target):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(source, f"{slug}/{family.replace(' ', '')}-Variable.ttf")
        z.write(ROOT / "round-sans" / "OFL.txt", f"{slug}/OFL.txt")


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "RoundSans-ROND.ttf"
    full = TTFont(source)
    names = full["name"]
    family = names.getBestFamilyName()
    version = re.search(r"[\d.]+", names.getDebugName(5)).group()

    # Pin every axis we do not offer on the page to its default.
    drop = {a.axisTag: None for a in full["fvar"].axes if a.axisTag not in KEEP}
    web = instancer.instantiateVariableFont(TTFont(source), drop)
    web.flavor = None
    ASSETS.mkdir(parents=True, exist_ok=True)
    plain = ROOT / "build" / "web.ttf"
    web.save(plain)
    present = {r.FeatureTag for t in ("GSUB", "GPOS") for r in web[t].table.FeatureList.FeatureRecord}
    if FEATURES - present:
        sys.exit(f"Missing features: {FEATURES - present}")
    woff2 = ASSETS / "webfont.woff2"
    slug = f"{family.replace(' ', '')}-{version}"
    for old in SITE.glob("*.zip"):
        old.unlink()
    archive = SITE / f"{slug}.zip"
    with ProcessPoolExecutor(2) as pool:
        jobs = [pool.submit(write_woff2, plain, woff2),
                pool.submit(write_zip, source, family, slug, archive)]
        check_shaping(source, plain)
        for job in jobs:
            job.result()

    groups = character_groups(full)
    axes = {a.axisTag: [a.minValue, a.defaultValue, a.maxValue]
            for a in full["fvar"].axes if a.axisTag in KEEP}
    data = {"name": family, "axes": axes, "groups": groups}
    (ASSETS / "font-data.js").write_text(
        "// Written by site/tools/refresh.py. Do not edit.\nwindow.FONT = "
        + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8", newline="\n")

    (SITE / "OFL.txt").write_bytes((ROOT / "round-sans" / "OFL.txt").read_bytes())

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
            "web-size": f"{woff2.stat().st_size / 1e6:.1f} MB",
        }
        for key, value in facts.items():
            html = re.sub(rf'(<span data-fact="{key}">)[^<]*', rf"\g<1>{value}", html)
        page.write_text(html, encoding="utf-8", newline="\n")

    print(f"{family} {version}: web font {woff2.stat().st_size / 1e6:.2f} MB, "
          f"download {archive.stat().st_size / 1e6:.2f} MB, "
          f"{sum(len(g['chars']) for g in groups)} characters")


if __name__ == "__main__":
    main()
