---
name: keep-project-light
description: Keeps any project clean, easy to find one's way in and cheap in tokens, whatever it is made with. Use when a project is messy, slow or full of leftovers ("разгреби", "приведи в порядок", "мусор", "clean up"), when tokens, limits, cost or cache are a topic, when agents read half the project for a small change, when choosing where things should live, or when writing AGENTS.md or CLAUDE.md.
---

# Keep it light

A good project is like a good workshop: one sees where things are, the bench is clear, and nobody reads a manual to find the hammer. What is pleasant for a person is cheap for an agent, it is the same quality.

## Where the cost comes from

An agent reads its whole chat again with every step. That is cheap as long as the beginning stays word for word the same and the pauses are short. So the price is made of **steps, size and breaks**, and nearly everything worth doing follows from that:

- **A small steady beginning.** What every chat loads (`AGENTS.md`, `CLAUDE.md`) says what this is, where things live and how to start and check it. About a page. What changes daily lives elsewhere, and is opened when needed.
- **Little to read for one change.** Things that change together lie together. One can use a part without reading its inside. Content that keeps growing is data, not code.
- **Silence by default.** Commands say little when all is well. Logs and everything that can be made again stay out of the chat and out of git.
- **Fewer, fuller steps.** Look at several things at once. Let long work run by itself instead of asking whether it is done. A helper that waits loses its cache within minutes, better it finishes and reports.
- **Fresh chats.** One task, one chat. What the next one must know stands in a file, in a few lines.

A high cache rate is a pleasant sign and not the goal. A short chat with a modest rate costs less than an endless one with a splendid rate.

## The shape

Each craft has grown its own habits of laying things out. Know them and follow them, people will expect them. Beyond that, let the shape come from what really changes together. Begin with almost nothing. A folder, a layer, a rule is earned when the second thing needs it. An empty structure is mess with good manners.

Where files cannot be read as text, as in engines, 3D and design programs, keep the thinking in text beside them: numbers, rules, a script that builds or describes the thing.

## Tidying what exists

Look first, touch later: what is this, what does somebody work on every day, what is only noise? Begin with what hurts most and risks least, usually made-again files in git, a bloated beginning, loud commands, copies nobody knows the meaning of. Small steps, each one still works. What is theirs, and what you do not understand, you ask about, and nothing gets deleted because of its name. Keys and passwords in the history come first of all, they need to be replaced.

You are done when a newcomer finds their way without you and everything works as before. Resist the great rebuild, it is the most expensive mess.

## Measuring, if you like

Numbers convince better than feelings. If Python is there, two helpers lie in `scripts/` beside this file. They send nothing anywhere.

- `doctor.py <folder>` shows noise, heavy files, doubles, leaked keys, and remembers its first look, so that later it says "was -> now". `--fix` only takes made-again files out of git and leaves them on the disk.
- `cache.py --here <folder>` reads the local logs of Claude Code and Codex: how many steps, how much came from the cache, what broke it.

Without them, judge by one question: how much must be read to change one small thing?
