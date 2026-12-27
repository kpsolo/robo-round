"""Set the font's name in every master. Edits the sources in place.

    python tools/rename.py round-sans/sources/RoundSans.designspace "Round Sans" [--version 0.100]

Removes Google as the maker and the Roboto trademark line, because this is a modified font.
Keeps the original copyright, designer credit and license, as the Open Font License requires.
Rebuild afterwards. File names keep "RobotoFlex", because the designspace and tools use them.
"""
import argparse, os, plistlib, re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("designspace"); ap.add_argument("name"); ap.add_argument("--version", default="0.100")
    a = ap.parse_args(); root = os.path.dirname(os.path.abspath(a.designspace)); major, minor = a.version.split(".")
    if len(minor) != 3 or not re.fullmatch(r"[A-Za-z0-9 ]{1,27}", a.name): raise SystemExit("use a plain name up to 27 characters and a version like 0.100")
    put = {"familyName": a.name, "macintoshFONDName": a.name, "openTypeNameUniqueID": f"{a.version};NONE;{a.name.replace(' ', '')}-Regular",
           "openTypeOS2VendorID": "NONE", "openTypeNameDescription": "A modified version of Roboto Flex with a roundness axis and Ukrainian improvements.",
           "versionMajor": int(major), "versionMinor": int(minor)}
    drop = ["trademark", "openTypeNameManufacturer", "openTypeNameManufacturerURL", "openTypeNameDesignerURL", "openTypeNameVersion"]
    changed = 0
    for u in dict.fromkeys(s.get("filename") for s in ET.parse(a.designspace).getroot().iter("source")):
        path = os.path.join(root, u, "fontinfo.plist")
        with open(path, encoding="utf-8", newline="") as f: old = f.read()
        nl = "\r\n" if "\r\n" in old else "\n"; new = old; before = plistlib.loads(old.encode())
        for k in drop: new = re.sub(rf"[ \t]*<key>{k}</key>\s*<string>[^<]*</string>\r?\n", "", new)
        for k, v in put.items():
            tag = "integer" if isinstance(v, int) else "string"; value = f"<{tag}>{escape(str(v))}</{tag}>"
            new, n = re.subn(rf"(<key>{k}</key>\s*)(<(string|integer)>[^<]*</\3>|<string/>)", lambda m: m[1] + value, new)
            if not n: new = re.sub(r"([ \t]*)(<key>familyName</key>)", lambda m: f"{m[1]}<key>{k}</key>{nl}{m[1]}{value}{nl}{m[0]}", new, count=1)
        want = {**{k: v for k, v in before.items() if k not in drop}, **put}
        if plistlib.loads(new.encode()) != want: raise SystemExit(f"{path}: unexpected result, nothing written to it")
        if new != old:
            changed += 1
            with open(path, "w", encoding="utf-8", newline="") as f: f.write(new)
    with open(a.designspace, encoding="utf-8", newline="") as f: old = f.read()
    new = re.sub(r'familyname="[^"]*"', f'familyname="{a.name}"', old)
    if new != old:
        with open(a.designspace, "w", encoding="utf-8", newline="") as f: f.write(new)
    print(f"{changed} masters renamed to {a.name} {a.version}")

if __name__ == "__main__":
    main()
