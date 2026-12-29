"""Publish the landing page to GitHub Pages.

    python site/tools/publish.py "What changed"     site/ to the gh-pages branch of kpsolo/robo-round
    python site/tools/publish.py --redirect         a redirect to the new address, to the old kpsolo/round-sans

Works in its own clones under build/, so nothing but the named files is pushed and your checkout stays as it is.
The first publish creates the gh-pages branch; then choose it once in the repository settings under Pages.
Run --redirect only when the new page is online. Commits use the GitHub no-reply address.
"""
import argparse
import shutil
import subprocess
from pathlib import Path

HOST = "https://github.com/"
NAME, EMAIL = "kpsolo", "764307+kpsolo@users.noreply.github.com"
ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"


def git(clone, *args):
    return subprocess.run(["git", "-C", str(clone), *args], check=True, text=True, stdout=subprocess.PIPE).stdout.strip()


def publish(source, repo, branch, clone, message):
    """Make the branch hold exactly the files in source (without tools), as one new commit."""
    url = f"{HOST}{repo}.git"
    if not clone.exists():
        clone.mkdir(parents=True)
        git(clone, "init", "-q")
        git(clone, "remote", "add", "origin", url)
    if git(clone, "remote", "get-url", "origin") != url:
        raise SystemExit(f"{clone} is not a clone of {repo}")
    for key, value in {"user.name": NAME, "user.email": EMAIL, "core.autocrlf": "false"}.items():
        git(clone, "config", key, value)

    if git(clone, "ls-remote", "--heads", "origin", f"refs/heads/{branch}"):
        git(clone, "fetch", "-q", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
        git(clone, "checkout", "-q", "-f", "-B", branch, f"refs/remotes/origin/{branch}")
    else:
        git(clone, "symbolic-ref", "HEAD", f"refs/heads/{branch}")
    for old in clone.iterdir():
        if old.name != ".git":
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    shutil.copytree(source, clone, dirs_exist_ok=True, ignore=shutil.ignore_patterns("tools", "__pycache__"))
    (clone / ".nojekyll").touch()  # serve the files as they are

    git(clone, "add", "-A")
    if not git(clone, "status", "--porcelain"):
        raise SystemExit(f"Nothing to publish: {repo} is up to date")
    git(clone, "commit", "-q", "-m", message)
    git(clone, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
    print(f"Published {git(clone, 'rev-parse', '--short', 'HEAD')} to {HOST}{repo}, branch {branch}")


def main():
    parser = argparse.ArgumentParser(description="Publish the landing page to GitHub Pages.")
    parser.add_argument("message", nargs="?", default="Update the page")
    parser.add_argument("--redirect", action="store_true", help="publish the redirect to the old repository instead")
    args = parser.parse_args()
    if args.redirect:
        publish(SITE / "tools" / "redirect", "kpsolo/round-sans", "main", ROOT / "build" / "redirect",
                "Round Sans is now Robo Round: send visitors to the new page")
    else:
        publish(SITE, "kpsolo/robo-round", "gh-pages", ROOT / "build" / "pages", args.message)


if __name__ == "__main__":
    main()
