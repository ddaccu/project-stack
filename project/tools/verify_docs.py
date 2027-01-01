"""Documents agents rely on: a small fixed start, tasks that name real files and an end, links that work.

  python tools/verify_docs.py
  python tools/verify_docs.py --self-test

Reads docs/tasks/ready/*.md, and the links of every other document except docs/tasks/done/, which is history.
AGENTS.md and CLAUDE.md are read at every call: short, and nothing in them that changes from day to day.
A file the task is going to create is marked: `src/new_thing.py` (new)
"""
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Something in backticks that looks like a path of this project: a slash, and an ending or a final slash.
FILE = re.compile(r"`((?![a-z]+://|[/~]|\.\.|[A-Z]:)[\w.-]+/(?:[\w./-]*\.\w+|[\w./-]*/|(?=`)))`( ?\((?:new|новый|новое|новая)\))?")
LINK = re.compile(r"\]\((?!\w+:|#)([^)#\s]+)")
DONE = re.compile(r"^(#+ *)?(\**)?(done when|готово, когда|готово, если)", re.I | re.M)
GAP = re.compile(r"(?<![\w`])<[a-zа-яё][^<>\n`]{2,}>", re.I)
MADE = (".work/", "build/", "dist/")      # output, it need not exist


DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b|\b\d{1,2}\.\d{1,2}\.20\d\d\b")
LONGEST = 100


def start(root):
    """What every chat loads before its first word, @imports included."""
    bad, todo, seen, lines = [], [root/"CLAUDE.md", root/"AGENTS.md"], set(), 0
    while todo:
        path = todo.pop().resolve()
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        text = path.read_text(encoding="utf-8")
        lines += len(text.splitlines())
        dates = DATE.findall(text)
        if dates:
            bad.append(f"{path.name}: {len(dates)} dates in the fixed start, such as {dates[0]}. What changes belongs into docs/NOW.md")
        todo += [path.parent/name for name in re.findall(r"(?:^|\s)@([\w./-]+\.\w+)", re.sub(r"```.*?```|`[^`]*`", "", text, flags=re.S))]
    if lines > LONGEST:
        bad.append(f"AGENTS.md and CLAUDE.md load {lines} lines into every chat, {LONGEST} are the limit. Move details to docs/ and name the file")
    return bad


def copies(root):
    """Codex reads .agents/skills, Claude Code .claude/skills. Who changes one has to change the other."""
    a, b = ({f.relative_to(root/place).as_posix(): f.read_bytes().replace(b"\r\n", b"\n") for f in (root/place).rglob("*") if f.is_file()}
            for place in (".agents/skills", ".claude/skills"))
    return [f"skills: {name} differs between .agents/skills and .claude/skills" for name in sorted(a.keys() & b.keys()) if a[name] != b[name]]


def check(root):
    bad = start(root)+copies(root)
    ready = sorted((root/"docs/tasks/ready").glob("*.md"))
    for path in ready:
        text = path.read_text(encoding="utf-8")
        for name, new in sorted(set(FILE.findall(text))):
            if name.startswith(MADE):
                continue
            there = (root/name).exists()
            if new and there:
                bad.append(f"{path.name}: {name} is marked (new) but is already there")
            if not new and not there and (name, "") in {(n, m) for n, m in FILE.findall(text)}:
                bad.append(f"{path.name}: {name} does not exist. Correct it or mark it (new)")
        if not DONE.search(text):
            bad.append(f"{path.name}: nobody can tell when it is done. Add a line that begins with 'Done when' or 'Готово, когда'")
        for gap in GAP.findall(re.sub(r"```.*?```", "", text, flags=re.S)):
            bad.append(f"{path.name}: a gap of the template is still open: {gap}")
    skip = {".git", ".work", "node_modules", "done", "archive", "skills", "vendor", "ThirdParty"}
    for path in sorted(root.rglob("*.md")):
        if skip.intersection(path.relative_to(root).parts):
            continue
        for target in LINK.findall(path.read_text(encoding="utf-8")):
            if not (path.parent/target.replace("%20", " ")).exists():
                bad.append(f"{path.relative_to(root).as_posix()}: dead link {target}")
    return bad, len(ready)


def self_test():
    good = "Build x. Look at `src/a.py`, write `src/b.py` (new), see [a](../../../src/a.py).\n\nDone when one can open it.\n"
    wrecks = {
        "a good task": (good, None),
        "a file nobody has": (good.replace("src/a.py`", "src/gone.py`"), "does not exist"),
        "new but there": (good.replace("src/b.py", "src/a.py"), "already there"),
        "no end": (good.replace("Done when", "Maybe"), "when it is done"),
        "a gap of the template": (good+"The point: <two or three sentences>", "gap of the template"),
        "a dead link": (good.replace("../src/a.py)", "../src/c.py)"), "dead link"),
        "Russian task": (good.replace("Done when one", "Готово, когда"), None),
    }
    long, dated = "x\n"*200, "Done on 2026-01-02\n"
    starts = {"a short start": ("Rules\n", "", None), "a start too long": (long, "", "every chat"), "a date in the start": (dated, "", "fixed start"),
              "an import counts too": ("see @docs/more.md\n", long, "every chat"), "a path does not": ("see `docs/more.md`\n", long, None)}
    missed = []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for place, text in ((".agents", "one"), (".claude", "two")):
            (root/place/"skills/x").mkdir(parents=True)
            (root/place/"skills/x/SKILL.md").write_text(text)
        missed += [] if any("differs" in f for f in check(root)[0]) else ["two copies of a skill that differ"]
    for title, (agents, more, expected) in starts.items():
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"docs").mkdir()
            (root/"AGENTS.md").write_text(agents)
            (root/"CLAUDE.md").write_text("@AGENTS.md\n")
            (root/"docs/more.md").write_text(more)
            found = check(root)[0]
            missed += [] if (not found if expected is None else any(expected in f for f in found)) else [f"{title}: {found}"]
    for title, (text, expected) in wrecks.items():
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"docs/tasks/ready").mkdir(parents=True)
            (root/"src").mkdir()
            (root/"src/a.py").write_text("")
            (root/"docs/tasks/ready/x.md").write_text(text, encoding="utf-8")
            found = check(root)[0]
            ok = not found if expected is None else any(expected in f for f in found)
            missed += [] if ok else [f"{title}: {found}"]
    print("\n".join("MISSED "+m for m in missed) or f"PASS: document check self-test, {len(wrecks)+len(starts)+1} trials")
    return not missed


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--self-test" in sys.argv:
        sys.exit(not self_test())
    problems, count = check(ROOT)
    for name in ("AGENTS.md", "docs/PROJECT.md"):
        gaps = len(GAP.findall((ROOT/name).read_text(encoding="utf-8"))) if (ROOT/name).exists() else 0
        if gaps:
            print(f"NOTE {name} still has {gaps} gaps of the template")
    print("\n".join(problems+[f"{count} tasks ready, {len(problems)} problems"]))
    sys.exit(bool(problems))
