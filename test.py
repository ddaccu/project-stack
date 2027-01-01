"""Checks the skills themselves: they can be found, stand alone, and their helpers work.   python test.py"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
bad = []
skills = [p for p in (HERE/"skills").iterdir() if p.is_dir()]
for skill in skills:
    text = (skill/"SKILL.md").read_text(encoding="utf-8")
    head = re.match(r"---\nname: ([a-z0-9-]{1,64})\ndescription: (.{1,1024})\n---\n", text)
    if not head or head[1] != skill.name or ": " in head[2]:
        bad.append(f"{skill.name}: name, description or its form")
    for path in skill.rglob("*.md"):
        said = path.read_text(encoding="utf-8")
        bad += [f"{skill.name}: dead link {t}" for t in re.findall(r"\]\((?!https?:)([^)#]+)\)", re.sub(r"```.*?```", "", said, flags=re.S)) if not (path.parent/t).exists()]
        bad += [f"{skill.name} leans on {o.name}, each has to work alone" for o in skills if o != skill and o.name in said]
for name in ("README.md", "LESSONS.md"):
    bad += [f"{name}: dead link {t}" for t in re.findall(r"\]\((?!https?:)([^)#]+)\)", (HERE/name).read_text(encoding="utf-8")) if not (HERE/t).exists()]
for path in (HERE/".claude-plugin").glob("*.json"):
    json.loads(path.read_text(encoding="utf-8"))
jobs = [subprocess.Popen([sys.executable, "-B", str(p), "--self-test"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for p in (HERE/"skills").glob("*/scripts/*.py")]
for job in jobs:
    said = job.communicate()[0].decode("utf-8", "replace")
    bad += [said] if job.returncode else []
print("\n".join(bad) or f"PASS: {len(skills)} skills, {len(jobs)} helpers")
sys.exit(bool(bad))
