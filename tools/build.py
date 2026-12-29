"""Build Robo Round and run every check. One build at a time.

    python tools/build.py                  whole font, then all checks (7 to 22 minutes)
    python tools/build.py --quick          only features changed: no new outlines (about 2 minutes)
    python tools/build.py --preview "їЖк"  small font with these characters only, no checks (about 20 seconds)
    python tools/build.py --check          only run the checks on the current build

Before a build it makes sure the generated data in the sources is up to date: latin_kerning.py,
ukrainian.py and cyrillic_kerning.py must have nothing left to change. Run them if it says so.
The build before this one is kept as build/previous.ttf, for before-and-after pictures, and the last
ten builds are kept in build/versions with their date and time.
After a build it writes build/tester.html, a page with a slider for every axis that can also show an
older version next to the new one (tools/tester.py).
Check results go to build/check-*.txt. The exit code is 0 only if the build and all checks pass.
"""
import argparse, glob, os, re, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = "robo-round/sources/RoboRound.designspace"
FONT = "build/RoboRound-ROND.ttf"
ORIGINAL = "robo-round/reference/RobotoFlex.ttf"                       # the unchanged Roboto Flex
BEFORE_LATIN = "robo-round/reference/RoboRound-before-latin-kerning.ttf"  # our build before latin_kerning.py
GENERATORS = ["latin_kerning.py", "ukrainian.py", "cyrillic_kerning.py", "ukrainian_pairs.py"]  # in the order they must run
CHECKS = {"round": ["check_round.py", FONT, ORIGINAL], "ukrainian": ["check_ukrainian.py", FONT],
          "cyrillic": ["check_cyrillic.py", FONT], "latin": ["check_latin.py", FONT, BEFORE_LATIN]}
LOCK = "build/.building"
VERSIONS, KEEP = "build/versions", 10                                  # the last builds are kept here
PY = [sys.executable, "-X", "utf8"]

def run(cmd, log=None):
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if log:
        with open(os.path.join(ROOT, log), "w", encoding="utf-8") as f: f.write(out.stdout + out.stderr)
    return out

def fontc(designspace, font, work):
    exe = os.path.join(ROOT, ".venv", "Scripts", "fontc.exe"); exe = exe if os.path.exists(exe) else shutil.which("fontc")
    if not exe: sys.exit("fontc not found; see Setup in README.md")
    out = run([exe, designspace, "-o", font, "-b", work], "build/fontc.log")
    if out.returncode:                                      # the warnings about group names are normal; show the rest
        print("\n".join([l for l in (out.stdout + out.stderr).splitlines() if "WARN" not in l][-15:])); sys.exit("fontc failed; full log in build/fontc.log")

def stale():
    """Generated data that the source scripts would still change."""
    out = []
    for g in GENERATORS:
        text = run(PY + ["-I", os.path.join("tools", g), SOURCES, "--check"]).stdout
        lines = [l.strip() for l in text.splitlines() if re.search(r"to write|to correct", l) or any(int(n) for n in re.findall(r"(\d+) (?:kerning |glyph )?files", l) if "would change" in l)]
        if lines: out.append(f"{g}: {lines[0][:150]}")
    return out

def checks():
    started = {}
    for name, cmd in CHECKS.items():
        missing = [p for p in cmd[1:] if not os.path.exists(os.path.join(ROOT, p))]
        if missing: print(f"check {name}: NOT RUN, missing {missing[0]}"); started[name] = None; continue
        log = open(os.path.join(ROOT, f"build/check-{name}.txt"), "w", encoding="utf-8")
        started[name] = (subprocess.Popen(PY + [os.path.join("tools", cmd[0])] + cmd[1:], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT), log)
    bad = 0
    for name, job in started.items():
        if not job: bad += 1; continue
        code = job[0].wait(); job[1].close()
        with open(os.path.join(ROOT, f"build/check-{name}.txt"), encoding="utf-8", errors="replace") as f: lines = f.read().splitlines()
        print(f"check {name}: {'ok' if not code else 'FAILED'}  ({lines[-1][:110] if lines else 'no output'})")
        if code:
            bad += 1
            for l in [l for l in lines if l.startswith(("FAIL", "Traceback")) or "Error" in l][:8]: print("   ", l[:230])
    return bad

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--quick", action="store_true"); ap.add_argument("--preview", metavar="TEXT"); ap.add_argument("--check", action="store_true")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args(); t = time.time(); os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    if a.check: sys.exit(1 if checks() else 0)
    lock = os.path.join(ROOT, LOCK)
    if os.path.exists(lock) and time.time() - os.path.getmtime(lock) < 1800:
        sys.exit(f"another build seems to be running ({LOCK} is {int(time.time() - os.path.getmtime(lock))} s old). Two builds would overwrite each other. If none is running, delete that file.")
    open(lock, "w").close()
    try:
        if a.preview:
            out = run(PY + ["tools/round_axis.py", SOURCES, "build/preview", "--text", a.preview, "--jobs", str(a.jobs)])
            if out.returncode: print(out.stdout[-800:], out.stderr[-1500:]); sys.exit("round_axis.py failed")
            fontc("build/preview/Round.designspace", "build/preview.ttf", "build/previewwork")
            print(f"build/preview.ttf ready in {time.time() - t:.0f} s (only the characters asked for; no checks)"); return
        old = stale()
        if old: sys.exit("generated data in the sources is out of date; run these first, in this order:\n  " + "\n  ".join(old))
        if os.path.exists(os.path.join(ROOT, FONT)):
            shutil.copy2(os.path.join(ROOT, FONT), os.path.join(ROOT, "build/previous.ttf"))
            os.makedirs(os.path.join(ROOT, VERSIONS), exist_ok=True)              # older builds, for the tester page to compare with
            shutil.copy2(os.path.join(ROOT, FONT), os.path.join(ROOT, VERSIONS, time.strftime("%Y-%m-%d %H.%M", time.localtime(os.path.getmtime(os.path.join(ROOT, FONT)))) + ".ttf"))
            for old in sorted(glob.glob(os.path.join(ROOT, VERSIONS, "*.ttf")))[:-KEEP]: os.remove(old)
        if a.quick:
            if not os.path.exists(os.path.join(ROOT, "build/round/Round.designspace")): sys.exit("no earlier full build to reuse; run without --quick")
            for ufo in glob.glob(os.path.join(ROOT, "robo-round/sources/1A-drawings/**/*.ufo"), recursive=True):
                for name in ("kerning.plist", "groups.plist"):
                    dst = os.path.join(ROOT, "build/round", os.path.basename(ufo), name)
                    # the round letters are as wide as the kerning allows (CLOSE in round_axis.py), so new kerning needs new outlines
                    if os.path.exists(os.path.join(ufo, name)) and os.path.exists(dst) and open(os.path.join(ufo, name), "rb").read() != open(dst, "rb").read():
                        sys.exit(f"{name} changed in {os.path.basename(ufo)}: the round outlines depend on it; run without --quick")
            fea = glob.glob(os.path.join(ROOT, "build/round/*/features.fea"))
            if len(fea) == 1: shutil.copy(os.path.join(ROOT, "robo-round/sources/1A-drawings/features/RobotoFlex.fea"), fea[0])
        else:
            out = run(PY + ["tools/round_axis.py", SOURCES, "build/round", "--jobs", str(a.jobs)])
            if out.returncode: print(out.stdout[-800:], out.stderr[-1500:]); sys.exit("round_axis.py failed")
            print(f"round outlines written, {time.time() - t:.0f} s")
        fontc("build/round/Round.designspace", FONT, "build/roundwork")
        print(f"{FONT} built, {time.time() - t:.0f} s")
        run(PY + ["tools/tester.py", FONT, "--out", "build/tester.html"]); print("build/tester.html written: open it to try every axis")
    finally:
        if os.path.exists(lock): os.remove(lock)
    bad = checks()
    print(f"done in {time.time() - t:.0f} s: " + ("everything passed" if not bad else f"{bad} checks failed or did not run"))
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
