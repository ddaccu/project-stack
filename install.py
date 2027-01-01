"""Puts the stack into a project, a new one or one that exists.   python install.py <folder>

Never overwrites a file that is already there: names it and goes on. Commits nothing."""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def install(target):
    if target == HERE or HERE in target.parents:
        raise SystemExit("Choose a folder outside of this one.")
    jobs = [(f, target/f.relative_to(HERE/"project")) for f in (HERE/"project").rglob("*") if f.is_file()]
    # Codex and Antigravity read .agents/skills, Claude Code reads .claude/skills. Plain copies: links break on Windows.
    jobs += [(f, target/place/"skills"/f.relative_to(HERE/"skills")) for place in (".agents", ".claude")
             for f in (HERE/"skills").rglob("*") if f.is_file()]
    git = lambda *a: subprocess.run(["git", *a], cwd=target, capture_output=True, text=True)
    target.mkdir(parents=True, exist_ok=True)
    fresh = bool(git("rev-parse", "--is-inside-work-tree").returncode)
    if fresh:
        git("init", "-b", "main").check_returncode()
    kept, made = [], 0
    for source, goal in jobs:
        if "__pycache__" in source.parts or ".work" in source.parts:
            continue
        if goal.name == "gitignore.txt":
            goal = goal.with_name(".gitignore")
        if goal.name == "gitattributes.txt":
            if not fresh:
                continue            # it would rewrite the line ends of a project that has its own ways
            goal = goal.with_name(".gitattributes")
        if goal.name == "AGENTS.md" and goal.exists() and goal.read_bytes() != source.read_bytes():
            goal = target/"docs/AGENTS.example.md"
            kept.append("AGENTS.md, a good example lies beside it in docs/AGENTS.example.md, delete it afterwards")
        if goal.exists():
            if goal.read_bytes() != source.read_bytes():
                kept.append(goal.relative_to(target).as_posix())
            continue
        goal.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, goal)
        made += 1
    hook = target/".githooks/pre-commit"
    hook.chmod(0o755)
    old = git("config", "core.hooksPath").stdout.strip()
    folder = target/git("rev-parse", "--git-path", "hooks").stdout.strip()
    own = old not in ("", ".githooks") or not old and folder.is_dir() and any(f.suffix != ".sample" for f in folder.iterdir())
    if own:
        print("This project has git hooks of its own, they stay. To join them add the line: python tools/check.py --staged")
    else:
        git("config", "core.hooksPath", ".githooks").check_returncode()
    print(f"{made} files added to {target}")
    if kept:
        print("Already there and left alone, compare them yourself:\n  "+"\n  ".join(kept))
    print("Next: fill in what stands between < > in AGENTS.md, or let the agent do it with the skill project-architecture.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    install(Path(sys.argv[1]).resolve())
