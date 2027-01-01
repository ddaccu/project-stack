"""Looks a project over: what it is, what is garbage, what makes it heavy for an agent. Changes nothing unless --fix.

  python doctor.py [folder]             the report, and "was -> now" when it looked at this project before
  python doctor.py [folder] --fix       adds the missing lines to .gitignore and takes generated files out of git.
                                        Every file stays on the disk, nothing is committed
  python doctor.py [folder] --again     forget the first look, begin a new "was"
  python doctor.py --self-test

GARBAGE   generated files that are in git or about to get there
SECRET    keys and passwords in git. Take them out AND replace them, git remembers the old ones
HEAVY     large binary files in git without LFS
TWICE     the same file under two names
OLD       names such as scene_final2, copy of, backup, .blend1
DISK      generated folders beside the project, they come back by themselves
START     what every chat loads before its first word
REPEATED  many lines of one shape in a row: usually content that sits in code
LONG      source files nobody reads in one look
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import date
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = json.loads((HERE/"kinds.json").read_text(encoding="utf-8"))
NOTES = Path(os.environ.get("TIDY_NOTES") or Path.home()/".cache/tidy-project")
SECRET = re.compile(r"(^|/)(\.env(\.(?!example|sample|template)\w+)?|id_rsa|id_ed25519|[\w.-]+\.(pem|p12|pfx|keystore|jks|mobileprovision)|AuthKey_\w+\.p8|credentials\.json|secrets?\.(json|ya?ml|toml))$", re.I)
OLD = re.compile(r"[ _-](backup|bak|final\d*|copy|копия)\d*( ?\(\d+\))?\.\w+$|(^|/)(copy of |копия )| \(\d\)\.\w+$|\.(bak|orig|blend\d+)$|(^|/)(new folder|новая папка)", re.I)
LOCK = re.compile(r"(^|/)(package-lock\.json|[\w.-]+\.lock|[\w.-]+lock\.ya?ml|Package\.resolved|project\.pbxproj)$")
CODE = re.compile(r"\.(py|js|jsx|ts|tsx|mjs|vue|svelte|css|scss|html|c|cc|cpp|cxx|h|hpp|inl|cs|swift|m|mm|kt|java|rs|go|jl|gd|lua|rb|php|ps1|sh|gdshader|hlsl|usf|glsl|cu|cuh|md)$", re.I)
TEXT, SAME, BIG = 800, 25, 5_000_000
IMPORT = re.compile(r"(?:^|\s)@([\w./-]+\.\w+)")


def pattern(line):
    """One line of .gitignore as a regular expression. Enough for the patterns in kinds.json."""
    only, body = line.endswith("/"), line.strip("/")
    text = re.escape(body).replace(r"\*\*/", "(.*/)?").replace(r"\*", "[^/]*").replace(r"\?", "[^/]").replace(r"\[", "[").replace(r"\]", "]")
    return ("^" if line.startswith("/") or "/" in body else "(^|.*/)")+text+("/" if only else "(/|$)")


def made_by(lines):
    rules = [(not l.startswith("!"), re.compile(pattern(l.lstrip("!")))) for l in lines if l and not l.startswith("#")]

    def test(name):
        result = False
        for yes, rule in rules:
            if result != yes and rule.match(name):
                result = yes
        return result
    return test


def git(root, *args):
    done = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=root, capture_output=True)
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def find_kinds(names):
    """(kind, folder) for every part of the project: a website beside an app are two."""
    found = []
    for kind, facts in KINDS.items():
        for mark in facts.get("marks", []):
            rule = re.compile(r"^((?:[^/]+/){0,3})"+re.escape(mark).replace(r"\*", "[^/]*")+"(/|$)")
            for name in names:
                hit = rule.match(name)
                if hit and (kind, hit[1]) not in found and not any(k == kind and hit[1].startswith(f) for k, f in found):
                    found.append((kind, hit[1]))
    # A Blender file inside a game is an ingredient, not the kind of the project.
    strong = [f for f in found if not KINDS[f[0]].get("weak")]
    return strong or found


def walk(root, skip):
    for folder, folders, files in os.walk(root):
        here = Path(folder).relative_to(root).as_posix()
        here = "" if here == "." else here+"/"
        folders[:] = [f for f in folders if f != ".git" and not skip(here+f+"/")]
        yield from (here+f for f in files)


def look(root):
    """Everything the report says, as plain data."""
    tracked = git(root, "ls-files", "-z")
    always = made_by(KINDS["any"]["ignore"])
    if tracked is not None:
        tracked = [n for n in tracked.split("\0") if n]
        names = tracked+[n for n in git(root, "ls-files", "-z", "--others", "--exclude-standard").split("\0") if n]
    else:
        names = list(walk(root, always))
    names = sorted({n for n in names if (root/n).is_file()})
    kinds = find_kinds(names)
    tests = [("", always)]+[(folder, made_by(KINDS[kind]["ignore"])) for kind, folder in kinds]
    made = lambda n: any(n.startswith(f) and test(n[len(f):]) for f, test in tests)
    lfs = git(root, "grep", "-h", "filter=lfs", "--", ".gitattributes", "*/.gitattributes") if tracked else ""
    lfs = made_by([line.split()[0] for line in (lfs or "").splitlines() if line.strip()])
    facts = {"files": len(names), "git": tracked is not None, "kinds": kinds, "disk": [], "found": defaultdict(list)}
    found, sizes, read = facts["found"], defaultdict(list), 0
    for name in names:
        size = (root/name).stat().st_size
        if SECRET.search(name):
            if tracked and name in set(tracked):
                found["SECRET"].append((size, name))
            continue
        if made(name):
            if tracked is not None:
                found["GARBAGE"].append((size, name))
            continue
        if OLD.search(name):
            found["OLD"].append((size, name))
        if size > 10000:
            sizes[size].append(name)
        if tracked and size > BIG and not lfs(name):
            found["HEAVY"].append((size, name))
        if LOCK.search(name) or size > 20_000_000 or not CODE.search(name):
            continue
        lines = (root/name).read_bytes().decode("utf-8", "replace").splitlines()
        read += size
        best = 0
        for shape, run in groupby(lines, lambda l: re.sub(r"\w*\d\w*|\"[^\"]*\"|'[^']*'", "#", l.strip())):
            best = max(best, sum(1 for _ in run) if "#" in shape else 0)
        if best >= SAME and not name.endswith((".md", ".css", ".svg")):
            found["REPEATED"].append((size, f"{name}, {best} lines in a row"))
        if len(lines) > TEXT:
            found["LONG"].append((size, f"{name}, {len(lines)} lines"))
    for size, same in sizes.items():
        if len(same) > 1:
            groups = defaultdict(list)
            for name in same:
                groups[hashlib.sha1((root/name).read_bytes()).hexdigest()].append(name)
            found["TWICE"] += [(size*(len(g)-1), " = ".join(g[:3])+(f" and {len(g)-3} more" if len(g) > 3 else "")) for g in groups.values() if len(g) > 1]
    for folder in sorted({f for _, f in kinds}|{""}):
        for child in (root/folder).iterdir():
            if child.is_dir() and child.name != ".git" and made(folder+child.name+"/"):
                size = sum(os.path.getsize(os.path.join(d, f)) for d, _, files in os.walk(child) for f in files if os.path.exists(os.path.join(d, f)))
                if size > 50e6:
                    facts["disk"].append((size, folder+child.name+"/"))
    lines, tokens, dates = start(root)
    if lines > 100 or dates:
        found["START"].append((0, f"{lines} lines, about {tokens} tokens in every chat"+(f", {dates} dates in it. What changes belongs into docs/NOW.md" if dates else "")))
    if not lines:
        found["START"].append((0, "no AGENTS.md: every chat has to find out anew what this is"))
    facts["numbers"] = {
        "garbage in git, MB": round(sum(s for s, _ in found["GARBAGE"])/1e6, 1),
        "garbage files": len(found["GARBAGE"]),
        "tokens before the first word": tokens,
        "source text, thousand tokens": round(read/3500),
        "findings": sum(map(len, found.values())),
    }
    facts["ignore"] = missing(root, kinds)
    return facts


def start(root):
    lines, size, dates, todo, seen = 0, 0, 0, [root/"CLAUDE.md", root/"AGENTS.md"], set()
    while todo:
        path = todo.pop().resolve()
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        text = path.read_text(encoding="utf-8", errors="replace")
        lines, size = lines+len(text.splitlines()), size+len(text.encode("utf-8"))
        dates += len(re.findall(r"\b20\d\d-\d\d-\d\d\b|\b\d{1,2}\.\d{1,2}\.20\d\d\b", text))
        todo += [path.parent/n for n in IMPORT.findall(re.sub(r"```.*?```|`[^`]*`", "", text, flags=re.S))]
    return lines, round(size/3.5), dates


def missing(root, kinds):
    """Lines each .gitignore lacks: {folder: [lines]}"""
    out = {}
    for folder in sorted({"", *(f for _, f in kinds)}):
        wanted = (KINDS["any"]["ignore"] if not folder else [])+[l for k, f in kinds if f == folder for l in KINDS[k]["ignore"]]
        path = root/folder/".gitignore"
        have = {l.strip().strip("/") for l in path.read_text(encoding="utf-8", errors="replace").splitlines()} if path.is_file() else set()
        lack = [l for l in dict.fromkeys(wanted) if l.strip("/") not in have]
        if lack:
            out[folder] = lack
    return out


def fix(root, facts):
    if not facts["git"]:
        print("This folder is not in git, so there is nothing to take out. Begin with: git init")
        return False
    if git(root, "diff", "--cached", "--name-only"):
        print("Something is already prepared for a commit here. Commit it first, then run --fix.")
        return False
    for folder, lines in facts["ignore"].items():
        path = root/folder/".gitignore"
        old = path.read_bytes().decode("utf-8", "replace") if path.is_file() else ""
        end = "\r\n" if "\r\n" in old else "\n"
        path.write_bytes((old+(end if old and not old.endswith("\n") else "")+end.join(lines)+end).encode("utf-8"))
        print(f"{folder}.gitignore: {len(lines)} lines added")
    tracked = set(git(root, "ls-files", "-z").split("\0"))
    out = [n for _, n in facts["found"]["GARBAGE"] if n in tracked]
    for i in range(0, len(out), 200):
        subprocess.run(["git", "rm", "-q", "--cached", "--", *out[i:i+200]], cwd=root, check=True)
    print(f"{len(out)} generated files taken out of git. They are still on the disk. Look at git status, then commit.")
    return True


def report(root, facts, notes):
    kinds = ", ".join(KINDS[k]["name"]+(f" in {f}" if f else "") for k, f in facts["kinds"]) or "unknown kind"
    print(f"{root.name}: {kinds}. {facts['files']} files, {'in git' if facts['git'] else 'NOT in git: nothing can be taken back'}\n")
    for kind in ("SECRET", "GARBAGE", "HEAVY", "TWICE", "OLD", "START", "REPEATED", "LONG"):
        rows = sorted(facts["found"][kind], key=lambda r: -r[0])
        if kind == "GARBAGE" and len(rows) > 6:
            by = defaultdict(lambda: [0, 0])
            for size, name in rows:
                parts = name.split("/")
                by["/".join(parts[:2])+"/" if len(parts) > 2 else name][0] += size
                by["/".join(parts[:2])+"/" if len(parts) > 2 else name][1] += 1
            rows = sorted(((s, f"{n}  {c} files") for n, (s, c) in by.items()), reverse=True)
        for size, text in rows[:6]:
            print(f"{kind:9}{f'{size/1e6:8.1f} MB  ' if size > 1e5 else ' '*13}{text}")
        if len(rows) > 6:
            print(f"{kind:9}{' '*13}and {len(rows)-6} more")
    for size, name in sorted(facts["disk"], reverse=True)[:5]:
        print(f"{'DISK':9}{size/1e6:8.0f} MB  {name}")
    lack = sum(map(len, facts["ignore"].values()))
    if lack:
        print(f"IGNORE   {' '*12}{lack} usual lines are missing in .gitignore")
    now = facts["numbers"]
    path = notes/(hashlib.sha1(str(root).lower().encode()).hexdigest()[:16]+".json")
    before = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    print()
    for name, value in now.items():
        was = before["numbers"].get(name) if before else None
        print(f"  {name:30}{f'{was} -> {value}' if was is not None and was != value else value}")
    if before:
        print(f"  (first look: {before['day']})")
    else:
        notes.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"day": str(date.today()), "numbers": now}), encoding="utf-8")
    if facts["found"]["GARBAGE"] or lack:
        print("\nSafe to repair now: the same command with --fix")


def self_test():
    with tempfile.TemporaryDirectory() as folder:
        root, missed = Path(folder)/"game", []
        def put(name, data):
            (root/name).parent.mkdir(parents=True, exist_ok=True)
            (root/name).write_bytes(data if isinstance(data, bytes) else data.encode())
        put("Harbor.uproject", "{}")
        put("Saved/Logs/a.log", "x"*200000)
        put("Plugins/Crane/Intermediate/b.obj", "x")
        put("Source/Harbor/Items.cpp", "\n".join(f'Add("item_{i}", {i});' for i in range(60)))
        put("Source/Harbor/build/Real.cpp", "int a;\n")
        put("Source/Harbor/Big.cpp", "\n".join("abcdefghij"[i % 10]*(i % 7+1) for i in range(900)))
        put("Content/Boat.uasset", b"\0"*20000)
        put("Content/Boat_final2.uasset", b"\0"*20000)
        put("Content/Clay_Old.uasset", b"1")
        put("Content/Sea.uasset", b"\0"*6_000_000)
        put(".env", "KEY=1")
        put(".env.example", "KEY=")
        put("AGENTS.md", "See @docs/more.md\n")
        put("docs/more.md", "since 2026-01-02\n"*120)
        put("site/package.json", "{}")
        put("site/dist/app.js", "x")
        for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x"]):
            subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
        facts = look(root)
        want = {"GARBAGE": ["Plugins/Crane/Intermediate/b.obj", "Saved/Logs/a.log", "site/dist/app.js"], "SECRET": [".env"], "HEAVY": ["Content/Sea.uasset"],
                "TWICE": ["Content/Boat.uasset = Content/Boat_final2.uasset"], "OLD": ["Content/Boat_final2.uasset"], "REPEATED": ["Source/Harbor/Items.cpp, 60 lines in a row"],
                "LONG": ["Source/Harbor/Big.cpp, 900 lines"]}
        for kind, names in want.items():
            have = sorted(n for _, n in facts["found"][kind])
            missed += [] if have == names else [f"{kind}: {have}"]
        missed += [] if facts["kinds"] == [("unreal", ""), ("web", "site/")] else [f"kinds {facts['kinds']}"]
        missed += [] if "121 lines" in facts["found"]["START"][0][1] and "120 dates" in facts["found"]["START"][0][1] else ["START"]
        def quiet(job, *args):
            with contextlib.redirect_stdout(io.StringIO()):
                return job(*args)
        quiet(report, root, facts, Path(folder)/"notes")
        quiet(fix, root, facts)
        after = look(root)
        missed += [] if not after["found"]["GARBAGE"] and not after["ignore"] else [f"after --fix: {after['found']['GARBAGE']} {after['ignore']}"]
        missed += [] if (root/"Saved/Logs/a.log").is_file() and (root/"site/dist/app.js").is_file() else ["--fix deleted a file from the disk"]
        missed += [] if quiet(fix, root, after) is False else ["--fix must refuse when something is staged"]
    print("\n".join("MISSED "+m for m in missed) or "PASS: doctor self-test")
    return not missed


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("folder", nargs="?", default=".")
    for flag in ("--fix", "--again", "--self-test"):
        ask.add_argument(flag, action="store_true")
    a = ask.parse_args()
    if a.self_test:
        sys.exit(not self_test())
    root = Path(a.folder).resolve()
    top = git(root, "rev-parse", "--show-toplevel")
    root = Path(top.strip()) if top else root
    if a.again:
        (NOTES/(hashlib.sha1(str(root).lower().encode()).hexdigest()[:16]+".json")).unlink(missing_ok=True)
    facts = look(root)
    if a.fix:
        sys.exit(not fix(root, facts))
    report(root, facts, NOTES)
