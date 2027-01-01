"""How well the cache works, read from the logs that Claude Code and Codex keep on this computer. Sends nothing anywhere.

  python cache.py [--here folder]    this project, last 7 days
  python cache.py --days 1
  python cache.py --all          every project
  python cache.py --self-test

hit      share of everything the model read that came from the cache. Healthy work on one task: above 90%, long tasks 95%.
calls    how often the model was asked. Every call reads the whole chat again, so this number drives the cost.
context  size of the chat at its largest. A high hit rate in a huge chat is still expensive.
BREAKS   calls that had to read the chat anew, with the likely reason.
"""
import json
import re
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

LOGS = {"claude": Path.home()/".claude/projects", "codex": Path.home()/".codex/sessions"}
BIG = 20000         # a smaller chat that is read anew costs next to nothing


def clock(row):
    return datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).timestamp()


def claude(path):
    """(time, model, all input, cached input, output) per call. One answer is logged in several rows with one id."""
    calls = {}
    for line in path.open(encoding="utf-8", errors="replace"):
        if '"usage"' not in line or '"assistant"' not in line:
            continue
        try:
            row = json.loads(line)
            m, u = row["message"], row["message"]["usage"]
            cached = u.get("cache_read_input_tokens") or 0
            total = (u.get("input_tokens") or 0)+(u.get("cache_creation_input_tokens") or 0)+cached
            if total:
                first = calls.get(m["id"], [clock(row)])[0]
                calls[m["id"]] = (first, m.get("model", ""), total, cached, u.get("output_tokens") or 0)
        except (ValueError, KeyError, TypeError):
            continue
    return list(calls.values())


def codex(path):
    calls, model, seen = [], "", None
    for line in path.open(encoding="utf-8", errors="replace"):
        if '"turn_context"' not in line and '"token_count"' not in line:
            continue
        try:
            row = json.loads(line)
            p = row["payload"]
            if row["type"] == "turn_context":
                model = p.get("model", model)
            elif p.get("type") == "token_count" and p.get("info"):
                u, total = p["info"]["last_token_usage"], p["info"]["total_token_usage"]
                if total != seen and u["input_tokens"]:
                    calls.append((clock(row), model, u["input_tokens"], u["cached_input_tokens"], u["output_tokens"]))
                seen = total
        except (ValueError, KeyError, TypeError):
            continue
    return calls


def breaks(calls):
    """Calls that found less than half of what the call before had already sent."""
    out = []
    for a, b in zip(calls, calls[1:]):
        if a[2] > BIG and b[3] < a[2]*.5:
            pause = (b[0]-a[0])/60
            why = f"model changed to {b[1]}" if a[1] != b[1] else "the chat was shortened" if b[2] < a[2]*.6 else \
                f"{pause:.0f} min pause" if pause > 5 else "something at the start changed: tools, settings or effort"
            out.append((b[0], b[2]-b[3], why))
    return out


def copies(project):
    """The project and its git worktrees: builders in copies belong to the same bill."""
    done = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=project, capture_output=True, text=True, encoding="utf-8")
    return {project, *(Path(line[9:]) for line in done.stdout.splitlines() if line.startswith("worktree "))}


def sessions(logs, since, project):
    project = copies(project) if project else None
    if logs["claude"].is_dir():
        names = {re.sub(r"[^A-Za-z0-9]", "-", str(p)).lower() for p in project or ()}
        for folder in logs["claude"].iterdir():
            if folder.is_dir() and (not names or folder.name.lower() in names):
                for path in folder.rglob("*.jsonl"):
                    if path.stat().st_mtime >= since:
                        yield "claude", path, claude(path)
    if logs["codex"].is_dir():
        for path in logs["codex"].rglob("*.jsonl"):
            if path.stat().st_mtime < since:
                continue
            if project:
                with path.open(encoding="utf-8", errors="replace") as file:
                    try:
                        cwd = json.loads(file.readline())["payload"].get("cwd", "")
                    except (ValueError, KeyError):
                        continue
                if Path(cwd) not in project:
                    continue
            yield "codex", path, codex(path)


def report(logs, since, project):
    found = [(tool, path, calls) for tool, path, calls in sessions(logs, since, project) if calls]
    if not found:
        print("No logs for this project in this time. Try --all or --days 30.")
        return []
    print(f"{'tool':8}{'chats':>6}{'calls':>7}{'read':>10}{'hit':>7}")
    for tool in logs:
        rows = [calls for t, _, calls in found if t == tool]
        if rows:
            read, hit = sum(c[2] for r in rows for c in r), sum(c[3] for r in rows for c in r)
            print(f"{tool:8}{len(rows):6}{sum(map(len, rows)):7}{read/1e6:9.1f}M{hit/read:7.1%}")
    print("\nThe dearest chats")
    for tool, path, calls in sorted(found, key=lambda f: -sum(c[2] for c in f[2]))[:8]:
        read, hit = sum(c[2] for c in calls), sum(c[3] for c in calls)
        print(f"  {datetime.fromtimestamp(calls[0][0]):%d.%m %H:%M}  {tool:7}{len(calls):5} calls  {read/1e6:6.1f}M  hit {hit/read:5.1%}"
              f"  context {max(c[2] for c in calls)//1000}k  {path.stem[-12:]}")
    broken = sorted((b for _, _, calls in found for b in breaks(calls)), key=lambda b: -b[1])
    print(f"\nBREAKS {len(broken)}, {sum(b[1] for b in broken)/1e6:.1f}M tokens read anew")
    causes = defaultdict(list)
    for _, tokens, why in broken:
        causes["pause longer than 5 min" if "pause" in why else why.split(" to ")[0]].append(tokens)
    for why, tokens in sorted(causes.items(), key=lambda c: -sum(c[1])):
        print(f"  {len(tokens):4} x {sum(tokens)/1e6:6.1f}M  {why}")
    return broken


def self_test():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        def say(minute, id, fresh, made, read, model="m1"):
            return json.dumps({"type": "assistant", "timestamp": datetime.fromtimestamp(1e9+minute*60).astimezone().isoformat(), "message": {
                "id": id, "model": model, "usage": {"input_tokens": fresh, "cache_creation_input_tokens": made, "cache_read_input_tokens": read, "output_tokens": 5}}})
        (root/"c/p").mkdir(parents=True)
        # a good call logged twice, then a pause, a new model, a shortened chat, a changed start
        (root/"c/p/a.jsonl").write_text("\n".join([say(0, "1", 0, 100000, 0), say(1, "2", 0, 1000, 100000), say(1, "2", 0, 1000, 100000),
            say(90, "3", 0, 102000, 0), say(91, "4", 0, 103000, 0, "m2"), say(92, "5", 0, 30000, 0, "m2"), say(93, "6", 0, 31000, 0, "m2"), "broken {"]), encoding="utf-8")
        calls = claude(root/"c/p/a.jsonl")
        why = [b[2] for b in breaks(calls)]
        x = lambda total, last: json.dumps({"timestamp": "2026-01-01T00:00:00Z", "type": "event_msg", "payload": {"type": "token_count", "info": {
            "total_token_usage": {"input_tokens": total}, "last_token_usage": {"input_tokens": last, "cached_input_tokens": last//2, "output_tokens": 1}}}})
        (root/"x.jsonl").write_text("\n".join([x(10, 10), x(10, 10), x(30, 20)]), encoding="utf-8")
        trials = {
            "one answer in two rows counts once": len(calls) == 6,
            "the good call is no break": len(why) == 4,
            "pause": "89 min pause" in why[0], "model": "m2" in why[1], "shortened": "shortened" in why[2], "start": "start changed" in why[3],
            "a repeated Codex row counts once": [c[2] for c in codex(root/"x.jsonl")] == [10, 20],
        }
    missed = [k for k, ok in trials.items() if not ok]
    print(f"MISSED {missed} {why}" if missed else f"PASS: cache report self-test, {len(trials)} trials")
    return not missed


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--self-test" in sys.argv:
        sys.exit(not self_test())
    days = float(sys.argv[sys.argv.index("--days")+1]) if "--days" in sys.argv else 7
    here = Path(sys.argv[sys.argv.index("--here")+1] if "--here" in sys.argv else ".").resolve()
    report(LOGS, time.time()-days*86400, None if "--all" in sys.argv else here)
