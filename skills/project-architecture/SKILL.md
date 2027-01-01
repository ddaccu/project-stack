---
name: project-architecture
description: Lays out a project so that AI agents find things fast, read little and keep the prompt cache hit rate around 95%. Use when starting a project or tidying an existing one, when writing or changing AGENTS.md or CLAUDE.md, when tokens, limits or cost are a topic ("кеш", "токены", "лимиты"), when agents read half the repository for a small change, or when two tasks keep colliding in the same files.
---

# An architecture agents can work in cheaply

The model reads the whole chat again at every call. The cache makes that cheap as long as **the beginning stays exactly the same** and **the pause is short**. So: a small fixed start, details on demand, everything that changes at the end.

## Four layers

| Layer | Where | Rule |
|---|---|---|
| Always read | `AGENTS.md` (`CLAUDE.md` only says `@AGENTS.md`) | Under 100 lines. Laws, map, commands. No dates, no status, no task list |
| Read when needed | `docs/*.md`, skills | One topic per file. The index says in one line when to open it |
| Changes daily | `docs/NOW.md`, `docs/tasks/` | State and next steps. Never copied into the fixed start |
| Never into the chat | logs, builds, generated and binary files | Written to `.work/`. The chat gets the verdict and the path |

An `@import` is loaded at the start and saves nothing. A plain path is opened only when needed.

## The code

- **One home for each thing.** One module, one folder, one reason to change. A task should touch one folder.
- **A narrow door.** Others use a module through one small public file. Reading that file is enough to use it.
- **Whole files fit into one look.** Split where a second topic begins, not at a line count.
- **Content is data.** What gets added often (items, texts, prices, levels, settings) lives in text files with one format and one loader. New content needs no new code.
- **Logic in text.** An agent cannot read or compare binary assets. In Unreal, Unity, Figma and the like keep rules and data in code, JSON or CSV, and let a script export what sits in binaries.
- **Names one can search for.** The same word in code, data, files and talk.
- **One command each** to build, check and start, listed in `AGENTS.md`. Quiet on success, short on failure.
- **Two builders never share a file.** A list everybody extends becomes a folder with one file per entry.

Do not build layers for a future nobody asked for. Draw a border when the second use appears.

## Habits that keep the hit rate

1. New task, new chat. Same task, same chat. Everything needed stands in the brief, so nobody explains it twice.
2. Choose model, effort and tools before the first message. Changing them in the middle can make the chat read anew.
3. Edit `AGENTS.md` between tasks, not during one.
4. **No long pauses inside a task.** The cache of a helper agent in Claude Code lasts about 5 minutes, of a main chat 30 to 60 on a subscription. So a helper never waits for a slow command or for somebody else: it finishes and reports, the main chat waits. Run long commands in the background and do something useful meanwhile, or split them. Do not ask every minute whether they are done: each question is a call.
5. Search first, then read the part. Send long output to `.work/` and show the last lines.
6. Put several independent lookups and edits into one call. The number of calls is the real price.
7. End a chat before it is full. Write what remains into the brief and start a fresh one: a shortened chat is read anew and has forgotten half.

## Measure, do not guess

`python tools/cache.py` reads the local logs and names hit rate, calls and the reasons for breaks.

- Under 90% in a long task: look at BREAKS. Usually a pause, then a shortened chat.
- Above 95% and still expensive: too many calls or a huge chat. The hit rate is a means. **A short chat with 85% is cheaper than an endless one with 98%.**

One measured project: 15,900 calls, 95.4% from the cache. Of 81 million tokens read anew, 63 went to helper agents that waited longer than five minutes for a test or a turn, 13 to shortened chats. Changed settings caused almost nothing, because nobody changed them.

## Tidying an existing project

Measure first. Then, in this order: shrink `AGENTS.md`, move its changing parts to `docs/NOW.md`, silence noisy commands, and only then split the one file every task collides in. No great rebuild.
