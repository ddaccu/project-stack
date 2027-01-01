"""What makes this project heavy to read for an agent. A report, it forbids nothing.

  python tools/weight.py
  python tools/weight.py --self-test

OUTPUT     logs, builds and generated files that are in git. Take them out: git rm --cached <file>, then .gitignore
REPEATED   many lines in a row that differ only in names and numbers. Usually content that sits in code: make it data
LONG       text files nobody reads in one look. Split only where a second topic begins
"""
import re
import subprocess
import sys
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MADE = re.compile(r"(^|/)(Binaries|Intermediate|Saved|DerivedDataCache|node_modules|__pycache__|\.venv)/|^(Library|Temp|obj|dist|build|out|target|coverage)/|\.(log|tmp|pyc|map|min\.js|min\.css)$")
LOCK = re.compile(r"(^|/)(package-lock\.json|[\w.-]+\.lock|[\w.-]+lock\.ya?ml)$")
DATA = re.compile(r"\.(csv|tsv|json|jsonl|xml|svg|ya?ml|txt|po)$")
LONG, SAME = 800, 25


def weigh(files):
    """files: (name, size, function that gives its first n bytes, all with -1)."""
    found = []
    for name, size, read in files:
        if MADE.search(name):
            found.append(("OUTPUT", size, name))
            continue
        if LOCK.search(name) or b"\0" in read(8000):
            continue
        data = read(-1)
        lines = data.decode("utf-8", "replace").splitlines()
        if not DATA.search(name):
            best = 0
            for shape, run in groupby(lines, lambda l: re.sub(r"\w*\d\w*|\"[^\"]*\"|'[^']*'", "#", l.strip())):
                best = max(best, sum(1 for _ in run) if "#" in shape else 0)
            if best >= SAME:
                found.append(("REPEATED", len(data), f"{name}  {best} lines of one shape in a row"))
        if len(lines) > LONG and not DATA.search(name):
            found.append(("LONG", len(data), f"{name}  {len(lines)} lines"))
    return sorted(found, key=lambda f: -f[1])


def self_test():
    say = lambda text: text.encode()
    files = [("src/a.py", say("import os\nprint(1)\n"*20)), ("Saved/Logs/x.log", say("x")), ("src/items.cpp", say("\n".join(f'Add("item_{i}", {i});' for i in range(60)))),
                   ("src/big.py", say("\n".join("abcdefghij"[i % 10]*(i % 7+1) for i in range(900)))), ("data/prices.csv", say("a;1\n"*2000)), (".claude/skills/build/SKILL.md", say("x")), ("build/app.js", say("x")), ("pic.png", b"\0"*99)]
    found = weigh([(name, len(data), lambda n, d=data: d if n < 0 else d[:n]) for name, data in files])
    kinds = sorted((kind, text.split()[0]) for kind, _, text in found)
    ok = kinds == [("LONG", "src/big.py"), ("OUTPUT", "Saved/Logs/x.log"), ("OUTPUT", "build/app.js"), ("REPEATED", "src/items.cpp")]
    print("PASS: weight self-test, 8 files" if ok else f"MISSED {kinds}")
    return ok


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--self-test" in sys.argv:
        sys.exit(not self_test())
    names = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8").split("\0")

    def reader(path):
        def read(n):
            with path.open("rb") as file:
                return file.read(n)
        return read
    rows = weigh([(n, (ROOT/n).stat().st_size, reader(ROOT/n)) for n in names if n and (ROOT/n).is_file()])
    for kind in ("OUTPUT", "REPEATED", "LONG"):
        mine = [r for r in rows if r[0] == kind]
        for _, size, text in mine[:12]:
            print(f"{kind:9}{size//1024:6} KB  {text}")
        if len(mine) > 12:
            print(f"{kind:9}and {len(mine)-12} more")
    print(f"{len(names)-1} files in git, {len(rows)} findings")
