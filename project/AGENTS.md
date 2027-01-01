# <project>: agent index

Read at the start of every chat, so it stays short and changes rarely. State and next steps are in `docs/NOW.md`.

## What this is
<One or two sentences: what one does with it, for whom, how it should feel.>

## Map
- `docs/PROJECT.md`: purpose and limits. Read before a new feature. Change only with the author's yes.
- `docs/NOW.md`: what is done, what is next, what waits for the author.
- `docs/tasks/ready/`: briefs to build. `docs/tasks/done/`: history, never instructions.
- `<folder>/`: <what lives there, and the file through which others use it>

## Commands
- Start: `<command>`
- Check: `python tools/check.py`, one part with `--only <name>`
- What costs tokens: `python tools/cache.py` (chats), `python tools/weight.py` (files)

## How to work
1. One cause or one topic per task, one chat per task.
2. Open the closest finished example first. Use what exists before making something new.
3. Search, then read the part you need. Long output goes to `.work/`, the chat gets the verdict.
4. The goal and its check are given, the way is yours. If a task contradicts `docs/PROJECT.md`, say so first.
5. Look at the result yourself and repair the worst before you report.
6. One topic per commit. Never `--no-verify`.
7. If a part is stuck, finish the rest and name it.
8. Close a task: add `## Result` (what works, what differs, what is weak or untried), move it to `docs/tasks/done/`, update `docs/NOW.md`.

## Must stay whole
- The author's data, and files they are changing right now.
- No secrets in git. No publishing, sending, paying or deleting without their yes.
- Only material whose licence allows it, with its source written down.

Passing checks mean "nothing known is broken". Never call it good, clear or beautiful because of them.
