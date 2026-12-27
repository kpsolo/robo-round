"""Copy site/ to the public repository that GitHub Pages serves.

Works in build/public, a separate clone, so this private repository and its history are never pushed.
Commits there use the GitHub no-reply address.

    python site/tools/publish.py "What changed"
"""
import shutil
import subprocess
import sys
from pathlib import Path

REPO = "kpsolo/round-sans"
NAME, EMAIL = "kpsolo", "764307+kpsolo@users.noreply.github.com"
ROOT = Path(__file__).resolve().parents[2]
CLONE = ROOT / "build" / "public"


def git(*args, capture=False):
    done = subprocess.run(["git", "-C", str(CLONE), *args], check=True, text=True, capture_output=capture)
    return done.stdout.strip() if capture else None


def main():
    message = sys.argv[1] if len(sys.argv) > 1 else "Update the page"
    if CLONE.exists():
        git("pull", "--ff-only", "-q")
    else:
        CLONE.parent.mkdir(exist_ok=True)
        subprocess.run(["git", "clone", "-q", f"https://github.com/{REPO}.git", str(CLONE)], check=True)
        git("symbolic-ref", "HEAD", "refs/heads/main")
    if not git("remote", "get-url", "origin", capture=True).endswith(f"{REPO}.git"):
        sys.exit("build/public is not a clone of the public repository")
    for old in CLONE.iterdir():
        if old.name != ".git":
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    shutil.copytree(ROOT / "site", CLONE, dirs_exist_ok=True, ignore=shutil.ignore_patterns("tools", "__pycache__"))
    git("config", "user.name", NAME)
    git("config", "user.email", EMAIL)
    git("config", "core.autocrlf", "false")
    git("add", "-A")
    if not git("status", "--porcelain", capture=True):
        sys.exit("Nothing to publish: the public repository is up to date")
    git("commit", "-q", "-m", message)
    git("push", "-q", "-u", "origin", "main")
    print(f"Published to https://github.com/{REPO}")


if __name__ == "__main__":
    main()
