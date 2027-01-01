---
name: write-task-brief
description: Turns a raw wish into a short brief for a building agent (Codex, Claude Code, Antigravity) that is exact about the goal and the end, and free about the way. Use when the user wants a prompt, a task or a queue of tasks for another agent or a fresh chat, says "напиши промпт", "сделай задание", "поставь в очередь", "write a brief", or complains that results come out correct but lifeless, generic or over-specified. Not for a small fix you can simply do yourself.
---

# A living brief

A builder follows what it is given. A list of requirements comes back as a list of requirements, built. A wish with its feeling, one worry, one good example and a clear end comes back as something with a character of its own.

So be exact about four things: **why, where, what must stay whole, when it is done.** Leave everything else open, and say that it is open.

## Before writing

1. Find the wish behind the words. "The page looks like a bank" was a wish to feel welcome.
2. Look at the project for a few minutes: the closest finished thing of the same kind, the place it goes to, what already exists and can be reused. Name only files and commits you have seen.
3. Find what is broken as a fact and what is a taste. A bug gets its symptom and the place it was seen. A taste gets quoted and is never turned into a ban. "All the cards are blue" means *they are samey*, not *no blue*.
4. Find the seam: what will the next task need from this one? One sentence saves a rebuild.
5. One brief is one thing somebody can walk up to and enjoy or use. Several topics are several briefs.

Ask the user only if the answer changes what gets built and nobody else can know it.

## The brief

Write it in the user's language, as one person tells another. 150 to 350 words are usually enough. Leave out a part that has nothing to say.

```text
Build <name>. Read <plan or rules file> first: <what is in it>.

<The user's own words, quoted, with their typos.>

The point: <two or three sentences. What the person does, sees and feels.
Where it stands. What life it has when nobody is looking.>
<The worry: what could make it dull, fake or annoying, and that solving it is part of the job.>
The rest is yours to invent, and a better idea may replace anything above.

<The seam: what comes next and what must be left ready for it.>

Where to look: <closest finished example, as a commit or file>, <place>, <data>, <skills>.

Must stay whole: <only real limits: user data, public actions, licences, money, files of others.>

Done when: <a person can do it from start to end>; <it survives a restart>;
<a test plays it, the clumsy and the broken way too>; <you opened fresh pictures
or the running thing yourself, repaired the worst and it is good>; <the project's
check passes>; <saved as a commit, findings written down>.

Work to the end in one go and decide for yourself. If a part is stuck, finish the
others and name it. Last message, at most ten lines: what is there, where to go and
what to press, what you added yourself, what was checked and how, what is weak or unchecked.
```

## What makes it work

- **Quote, do not translate.** The user's sentence carries the mood. Your summary of it loses that.
- **One worry beats ten requirements.** "They fear it gets boring, so it must be interesting the twentieth time" gives the builder a problem worth solving.
- **Freedom needs to be said.** Builders fill silence with caution. Write that taste is trusted.
- **Name one example of the right quality** and why it is good. It replaces a page of style rules.
- **A look at the result belongs to the job.** The builder opens its own pictures and repairs the worst before it reports. Passing tests say nothing about beauty.
- **Done is something a person can do,** never a count of objects, colours or lines.
- **Honest ending.** Ask for what is weak and what nobody checked. That list is the start of the next brief.

## What kills it

- Numbers for things of taste: how many, which colours, which sizes. Numbers belong to real limits.
- Bans made out of complaints. Write the wanted feeling instead.
- Step by step instructions for how to build. They describe the first idea, not the best one.
- Caps on rounds, calls or time. Say what quality is needed instead.
- Praise words: stunning, premium, cozy vibes. Say what is seen, heard and touched.
- The history of the chat. The builder needs the result of it, not the way there.

## Check before sending

Read it as somebody who knows nothing. Then ask:

1. Could I tell from it what the user will *feel*?
2. Does any sentence forbid a good idea without need? Delete it.
3. Is each named file, commit and command real?
4. Would two good builders make two different, both right results? If only one result is possible, it is a specification. If the results could miss each other completely, the point is unclear.
5. Can the end be checked by doing something?

## Further reading, only when needed

- [references/examples.md](references/examples.md): a flat brief and a living one for the same wish, and a repair with a fact and a taste in it.
