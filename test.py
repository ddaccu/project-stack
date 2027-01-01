"""Tests the stack itself: installs it into empty and existing projects and tries the hook.   python test.py"""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
failed = []


def check(ok, what):
    print("ok     " if ok else "FAILED ", what)
    if not ok:
        failed.append(what)


def run(folder, *command):
    done = subprocess.run(command, cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.returncode == 0, done.stdout+done.stderr


def git(folder, *args):
    return run(folder, "git", "-c", "user.name=test", "-c", "user.email=test@example.com", *args)


for skill in sorted((HERE/"skills").iterdir()):
    text = (skill/"SKILL.md").read_text(encoding="utf-8")
    head = re.match(r"---\nname: (\S+)\ndescription: (.+)\n---\n", text)
    check(head and head[1] == skill.name and len(head[2]) < 1000 and len(text.splitlines()) < 120, f"skill {skill.name} can be found and is short")
    for target in re.findall(r"\]\((?!https?:)([^)#]+)\)", text):
        check((skill/target).exists(), f"skill {skill.name} links to {target}")
for path in (HERE/"README.md", HERE/"LESSONS.md"):
    for target in re.findall(r"\]\((?!https?:)([^)#]+)\)", path.read_text(encoding="utf-8")):
        check((HERE/target).exists(), f"{path.name} links to {target}")

def new_project(folder):
    new = Path(folder)/"новый проект"
    ok, said = run(HERE, sys.executable, "install.py", str(new))
    check(ok, "installs into a new folder with spaces and Cyrillic letters")
    ok, said = run(new, sys.executable, "tools/check.py")
    check(ok, "a fresh project passes its own check"+("" if ok else "\n"+said))
    git(new, "add", "-A")
    ok, said = git(new, "commit", "-m", "start")
    check(ok and "PASS" in said, "the hook runs at the first commit")
    check("LF will be replaced" not in said, "no wall of warnings about line ends")
    (new/"AGENTS.md").write_text("x\n"*300)
    git(new, "add", "-A")
    (new/"AGENTS.md").write_text("short\n")
    ok, said = git(new, "commit", "-m", "sly")
    check(not ok and "changed again after git add" in said, "the hook is not fooled by a good file beside a bad commit")
    git(new, "reset", "-q", "--hard")
    (new/"docs/tasks/ready/x.md").write_text("Build `src/gone.py`.\n\nDone when it runs.\n", encoding="utf-8")
    git(new, "add", "-A")
    ok, said = git(new, "commit", "-m", "bad")
    check(not ok and "src/gone.py" in said, "the hook stops a task about a file nobody has")
    git(new, "reset", "-q", "--hard")
    copy = new.parent/"copy"
    git(new.parent, "clone", "-q", "-c", "core.autocrlf=true", str(new), str(copy))
    check(b"\r" not in (copy/".githooks/pre-commit").read_bytes(), "the hook keeps its line ends in a copy")
    (new/"AGENTS.md").write_text("mine", encoding="utf-8")
    ok, said = run(HERE, sys.executable, "install.py", str(new))
    check(ok and (new/"AGENTS.md").read_text() == "mine" and "AGENTS.md" in said and (new/"docs/AGENTS.example.md").exists(), "a second run overwrites nothing and names it")


def old_project(folder):
    old = Path(folder)/"old"
    old.mkdir()
    git(old, "init")
    (old/".git/hooks").mkdir(exist_ok=True)
    (old/".git/hooks/pre-commit").write_text("#!/bin/sh\n")
    (old/"README.md").write_text("old\n")
    ok, said = run(HERE, sys.executable, "install.py", str(old))
    check(ok and "hooks of its own" in said and not git(old, "config", "core.hooksPath")[1], "hooks of an existing project stay")


with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor() as pool:
    for job in [pool.submit(part, folder) for part in (new_project, old_project)]:
        job.result()
print(f"FAILED {len(failed)}" if failed else "PASS")
sys.exit(bool(failed))
