"""Draw text in one or more fonts at chosen variable-font settings and save a screenshot.

    python compare.py --font OLD.ttf --font NEW.ttf --text "їїЖк" --style "wght=800,wdth=115" --base "ROND=100" --out shot.png

Each style is drawn once per font, in the order given, so before and after sit under each other.
Without --style it draws a spread of extremes from the axes of the last font: default, heaviest,
lightest, narrowest, widest, largest and smallest optical size, slanted.
--base holds settings for every row (a style overrides them). --features turns OpenType features on.
Needs fontTools and Chrome or Edge.
"""
import argparse, html, os, pathlib, shutil, subprocess, sys, tempfile
from fontTools.ttLib import TTFont

BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium", "chromium-browser"]
COLOURS = ["#b03030", "#1d3b33", "#2456a6", "#7a5a00"]

def settings(text):
    return {k.strip(): float(v) for k, v in (p.split("=") for p in text.split(",") if p.strip())}

def extremes(axes):
    lo, hi = (lambda t: axes[t][0]), (lambda t: axes[t][1]); heavy = {"wght": hi("wght")} if "wght" in axes else {}
    out = [{}]
    if "wght" in axes: out += [heavy, {"wght": lo("wght")}]
    if "wdth" in axes: out += [{"wdth": lo("wdth"), **heavy}, {"wdth": hi("wdth"), **heavy}]
    if "opsz" in axes: out += [{"opsz": hi("opsz"), **heavy}, {"opsz": lo("opsz")}]
    if "slnt" in axes: out += [{"slnt": lo("slnt"), **heavy}]
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--font", action="append", required=True); ap.add_argument("--text", required=True)
    ap.add_argument("--style", action="append"); ap.add_argument("--base", default=""); ap.add_argument("--features", default="")
    ap.add_argument("--size", type=int, default=120); ap.add_argument("--width", type=int, default=1800); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    fonts = [os.path.abspath(f) for f in a.font]
    font = TTFont(fonts[-1]); axes = {x.axisTag: (x.minValue, x.maxValue) for x in font["fvar"].axes} if "fvar" in font else {}
    base = settings(a.base); styles = [settings(s) for s in a.style] if a.style else extremes(axes)
    unknown = {k for s in styles + [base] for k in s} - set(axes)
    if unknown: sys.exit(f"the font has no axis {sorted(unknown)}; it has {sorted(axes)}")
    feats = ",".join(f"'{f.strip()}'" for f in a.features.split(",") if f.strip()) or "normal"
    css = "".join(f'@font-face{{font-family:F{i};src:url("{pathlib.Path(f).as_uri()}")}}' for i, f in enumerate(fonts))
    rows = []
    for s in styles:
        s = {**base, **s}; var = ",".join(f"'{k}' {v:g}" for k, v in s.items()) or "normal"
        for i, f in enumerate(fonts):
            label = f"{os.path.basename(f)} | {' '.join(f'{k} {v:g}' for k, v in s.items()) or 'default'}"
            rows.append(f'<small>{html.escape(label)}</small><div style="font-family:F{i};color:{COLOURS[i % len(COLOURS)]};font-variation-settings:{var}">{html.escape(a.text)}</div>')
    page = (f'<!doctype html><meta charset="utf-8"><style>{css}body{{margin:10px;background:#fff}}small{{font:13px Arial;color:#666;display:block}}'
            f'div{{font-size:{a.size}px;line-height:1.15;white-space:nowrap;font-optical-sizing:none;font-feature-settings:{feats}}}</style>' + "".join(rows))
    browser = next((b for b in BROWSERS if os.path.exists(b) or shutil.which(b)), None)
    if not browser: sys.exit("Chrome or Edge not found")
    out = os.path.abspath(a.out); height = int(len(rows) * (a.size * 1.15 + 16) + 30)
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "page.html")
        with open(path, "w", encoding="utf-8") as f: f.write(page)
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", f"--user-data-dir={os.path.join(tmp, 'profile')}",
                        f"--window-size={a.width},{height}", "--virtual-time-budget=5000", f"--screenshot={out}", pathlib.Path(path).as_uri()],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    if not os.path.exists(out): sys.exit("the browser made no screenshot")
    print(f"{out}: {len(rows)} rows, {a.width} x {height}")

if __name__ == "__main__":
    main()
