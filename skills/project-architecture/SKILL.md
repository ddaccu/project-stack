---
name: project-architecture
description: Lays out a project so that AI agents find things fast, read little and keep the prompt cache warm. Use when starting a project or tidying an existing one, when writing or changing AGENTS.md or CLAUDE.md, when tokens, limits or cost are a topic ("кеш", "токены", "лимиты"), when agents read half the repository for a small change, or when two tasks keep colliding in the same files.
---

# An architecture agents can work in cheaply

The model reads the whole chat again at every call. The cache makes that cheap as long as **the beginning stays exactly the same** and **the pause is short**. So: a small fixed start, details on demand, everything that changes at the end.

## Four layers

| Layer | Where | Rule |
|---|---|---|
| Always read | `AGENTS.md` (`CLAUDE.md` only says `@AGENTS.md`) | Under 100 lines together, `tools/verify_docs.py` counts. Laws, map, commands. No dates, no status, no task list |
| Read when needed | `docs/*.md`, skills | One topic per file. The index says in one line when to open it |
| Changes daily | `docs/NOW.md`, `docs/tasks/` | State and next steps. Never copied into the fixed start |
| Never into the chat | logs, builds, generated and binary files | Written to `.work/`. The chat gets the verdict and the path |

An `@import` is loaded at the start and saves nothing. A plain path is opened only when needed.

## The code

- **One home for each thing.** One module, one folder, one reason to change. A task should touch one folder.
- **A narrow door.** Others use a module through one small public file. Reading that file is enough to use it.
- **Files fit into one look,** a few hundred lines. Split where a second topic begins.
- **Content is data.** What gets added often (items, texts, prices, levels, settings) lives in text files with one format and one loader. New content needs no new code. If somebody who does not program edits it, choose a format their program opens, write a half-page how-to and let a check catch their slips.
- **Logic in text.** An agent cannot read or compare binary assets. In Unreal, Unity, Figma and the like keep rules and data in code, JSON or CSV, and let a script of the editor export what sits in binaries. Where the editor is missing, say what nobody could build or open.
- **Names one can search for.** The same word in code, data, files and talk.
- **One command each** to build, check and start, listed in `AGENTS.md`. Quiet on success, short on failure.
- **Two builders never share a file.** A list everybody extends becomes a folder with one file per entry.

Do not build layers for a future nobody asked for. Draw a border when the second use appears.

## While working

1. **Never wait inside a helper agent.** In Claude Code its cache lasts about 5 minutes, that of a main chat 30 to 60 on a subscription. A helper that meets a slow command or a queue finishes and reports, the main chat waits.
2. Run long commands in the background or split them. Do not ask every minute whether they are done: each question is a call, and every call reads the whole chat.
3. Search first, then read the part. Long output goes to `.work/`, the chat gets the last lines.
4. Put independent lookups and edits into one call.
5. Do not touch `AGENTS.md` in the middle of other work.

## What to tell the person

- New task, new chat. Everything needed stands in the brief.
- Choose model, effort and tools before the first message, changing them can make the chat read anew.
- End a chat before it is full: a shortened chat is read anew and has forgotten half.

## Measure, do not guess

`python tools/cache.py` shows hit rate, calls and the reasons for breaks. Healthy long work reaches about 95%. Below 90% look at BREAKS: usually waiting helpers, then shortened chats. Above 95% and still expensive means too many calls or a huge chat: **a short chat with 85% is cheaper than an endless one with 98%.**

(Measured over 15,900 calls: 95.4% from the cache. Of 81 million tokens read anew, 63 went to helpers that waited longer than five minutes.)

## Tidying an existing project

Here `AGENTS.md` is the task, so change it. Look with `python tools/weight.py`, and with `tools/cache.py` if there are logs. Then the cheapest first:

1. Output out of git: logs, builds, generated files.
2. Shrink `AGENTS.md`. What changes goes to `docs/NOW.md`, a rule that can be checked becomes a check, a diary stays in the git history.
3. Content out of code into data, and prove by script that nothing got lost.
4. Silence noisy commands.
5. Split the one file in which every task collides, if it still collides.

Done when `tools/weight.py` names nothing that surprises you, a fresh chat can find the right file from `AGENTS.md` alone, and everything works as before. No great rebuild.
