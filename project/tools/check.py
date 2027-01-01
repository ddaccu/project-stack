"""The gate. Runs the light scripts listed in tools/checks.json and names every failure, not only the first.

  python tools/check.py                 everything that is always worth running
  python tools/check.py --staged        only rows marked "commit" whose files are in this commit (the git hook)
  python tools/check.py --since <ref>   the normal run, plus the slow rows whose files changed since <ref>
  python tools/check.py --all           really everything, slow rows too
  python tools/check.py --only a,b      these rows
  python tools/check.py --plan          say what would run, run nothing
  python tools/check.py --self-test     prove that the gate itself is not blind

A row:  {"name": "links", "run": "{python} tools/verify_docs.py", "files": "^docs/", "when": "commit",
         "advice": "what to do when it fails", "alone": false}
  files    regular expression over paths. Without it the row belongs to every file.
  when     commit   fast, also runs in the hook
           gate     (default) runs in every full check
           touched  slow, for example a game test: only when its files changed, or with --all
  alone    true keeps it from running beside others, for programs that share a cache or a graphics card
  limit    seconds until it counts as hung, 600 by default
{python} is this Python. Any other {name}, for example {node} or {unreal}, is the program in the environment
variable NAME, or the one of that name on PATH.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WHEN = ("commit", "gate", "touched")


def program(name):
    found = os.environ.get(name.upper()) or shutil.which(name)
    if not found:
        raise LookupError(f"{name} was not found. Put it on PATH or set the environment variable {name.upper()}.")
    return f'"{found}"'


def git(root, *args):
    # core.quotepath: otherwise git writes names with Cyrillic or Japanese letters as numbers.
    done = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise SystemExit(f"git {' '.join(args)}: {done.stderr.strip()}")
    return [line for line in done.stdout.splitlines() if line]


def load(root):
    rows = json.loads((root/"tools/checks.json").read_text(encoding="utf-8"))
    for row in rows:
        row.setdefault("when", "gate")
        if row["when"] not in WHEN or not row.get("name") or not row.get("run"):
            raise SystemExit(f"tools/checks.json: bad row {row}")
        re.compile(row.get("files", ""))
    names = [r["name"] for r in rows]
    if len(set(names)) < len(names):
        raise SystemExit("tools/checks.json: two rows share a name")
    return rows


def choose(rows, staged=None, changed=None, every=False, only=()):
    """Which rows run. `staged` and `changed` are lists of paths, or None when that mode is off."""
    def touches(row, paths):
        return any(re.search(row.get("files", ""), p) for p in paths)
    if only:
        unknown = set(only)-{r["name"] for r in rows}
        if unknown:
            raise SystemExit(f"No such check: {', '.join(sorted(unknown))}. Known: {', '.join(r['name'] for r in rows)}")
        return [r for r in rows if r["name"] in only]
    if staged is not None:
        return [r for r in rows if r["when"] == "commit" and touches(r, staged)]
    return [r for r in rows if every or r["when"] != "touched" or changed is not None and touches(r, changed)]


def stop(job):
    """The shell and everything it started. Killing only the shell leaves the hung program holding the pipe."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(job.pid)], capture_output=True)
    else:
        os.killpg(job.pid, signal.SIGKILL)
    job.communicate()


def run(row, root):
    start = time.monotonic()
    try:
        command = re.sub(r"\{([a-z]\w*)\}", lambda m: f'"{sys.executable}"' if m[1] == "python" else program(m[1]), row["run"])
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        job = subprocess.Popen(command, shell=True, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               env=env, stdin=subprocess.DEVNULL, start_new_session=os.name != "nt")
        try:
            said = job.communicate(timeout=row.get("limit", 600))[0].decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            stop(job)
            raise
        good = job.returncode == 0
    except LookupError as error:
        good, said = False, str(error)
    except subprocess.TimeoutExpired:
        good, said = False, f"Still running after {row.get('limit', 600)} s, counted as hung."
    took = time.monotonic()-start
    lines = [l for l in said.splitlines() if l.strip()]
    show = [l for l in lines if l.startswith("NOTE")] if good else lines[-25:]
    if not good and len(lines) > 25:
        log = root/".work"/f"check_{re.sub(r'[^a-zA-Z0-9]+', '_', row['name'])}.log"
        log.parent.mkdir(exist_ok=True)
        log.write_text(said, encoding="utf-8")
        show.insert(0, f"{len(lines)-25} more lines stand in .work/{log.name}")
    print("\n".join([f"  {'ok    ' if good else 'FAILED'} {row['name']}  {took:.1f} s"]+[f"         {l}" for l in show]), flush=True)
    return good


def gate(rows, root):
    start = time.monotonic()
    together, alone = [r for r in rows if not r.get("alone")], [r for r in rows if r.get("alone")]
    with ThreadPoolExecutor(4) as pool:
        results = dict(zip([r["name"] for r in together], pool.map(lambda r: run(r, root), together)))
    for row in alone:
        results[row["name"]] = run(row, root)
    bad = [r for r in rows if not results[r["name"]]]
    for row in bad:
        print(f"FAILED {row['name']}. {row.get('advice', '')}")
    print(f"{'FAILED '+str(len(bad)) if bad else 'PASS'}: {len(rows)} checks in {time.monotonic()-start:.0f} s")
    return not bad


def self_test():
    """A gate that never failed proves nothing. Plant a failure, a crash and a hang, and the rules for choosing."""
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root/"tools").mkdir()
        rows = [
            dict(name="good", run='{python} -c "print(1)"', when="commit", files="^docs/"),
            dict(name="red", run='{python} -c "import sys; sys.exit(3)"', advice="advice is shown"),
            dict(name="hung", run='{python} -c "import time; time.sleep(20)"', limit=1),
            dict(name="missing", run="no_such_program_here"),
            dict(name="slow", run='{python} -c "print(2)"', when="touched", files="^src/"),
        ]
        (root/"tools/checks.json").write_text(json.dumps(rows), encoding="utf-8")
        rows = load(root)
        begun = time.monotonic()
        hung = not gate(rows[2:3], root)
        name = lambda chosen: [r["name"] for r in chosen]
        trials = {
            "a good row passes": gate(rows[:1], root),
            "a red row stops the gate": not gate(rows[1:2], root),
            "a hung row stops the gate": hung,
            "and is really stopped, with its children": time.monotonic()-begun < 10,
            "a missing program stops the gate": not gate(rows[3:4], root),
            "one red row among good ones": not gate(rows[:2], root),
            "the hook runs rows of the commit": name(choose(rows, staged=["docs/a.md"])) == ["good"],
            "the hook skips other files": choose(rows, staged=["src/a.py"]) == [],
            "slow rows stay out": "slow" not in name(choose(rows)),
            "slow rows join when touched": "slow" in name(choose(rows, changed=["src/a.py"])),
            "slow rows skip foreign changes": "slow" not in name(choose(rows, changed=["docs/a.md"])),
            "--all means all": len(choose(rows, every=True)) == 5,
        }
    missed = [k for k, ok in trials.items() if not ok]
    print("\n".join("MISSED "+m for m in missed) or f"PASS: gate self-test, {len(trials)} trials. The failures above were planted.")
    return not missed


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag in ("--staged", "--all", "--plan", "--self-test"):
        ask.add_argument(flag, action="store_true")
    ask.add_argument("--since")
    ask.add_argument("--only", default="")
    a = ask.parse_args()
    if a.self_test:
        return self_test()
    staged = git(ROOT, "diff", "--cached", "--name-only") if a.staged else None
    changed = git(ROOT, "diff", "--name-only", a.since)+git(ROOT, "ls-files", "--others", "--exclude-standard") if a.since else None
    rows = choose(load(ROOT), staged, changed, a.all, [n.strip() for n in a.only.split(",") if n.strip()])
    if staged:
        # The scripts read the folder, not the commit. Where the two differ they would praise the wrong file.
        both = [p for p in git(ROOT, "diff", "--name-only") if p in staged and any(re.search(r.get("files", ""), p) for r in rows)]
        if both:
            print("FAILED: changed again after git add, so the checks would read another version than the commit:\n  "+"\n  ".join(both))
            return False
    if a.plan:
        print("\n".join(f"  {r['name']}: {r['run']}" for r in rows) or "  nothing")
        return True
    return gate(rows, ROOT) if rows else True


if __name__ == "__main__":
    sys.exit(not main())
