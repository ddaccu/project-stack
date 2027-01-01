---
name: run-a-step
description: Runs a piece of work from a remark to something the person can try, without waste. Use when they say "следующий шаг", "построй", "продолжай", send a list of remarks, want work to go on unattended or in parallel, or when progress is slow and agents wait for each other.
---

# One thing at a time, soon in their hands

The person pays with waiting.

## Before
1. **Sort the remarks:** blocks, confuses, taste. Repair blockers, hand over, then the rest.
2. **Find causes, not places.** Ten remarks are usually three causes. Repair where it is made, then search everywhere for the same.
3. **Small** (one cause, one or two files): do it now. **Large:** one brief with `living-brief`, one fresh chat. For Codex on Windows: `powershell -File tools/step.ps1 -Name <name>`.
4. Make a git tag as the way back.

## During
- While building run only the check of what you changed. The full check runs once at the end.
- Look at the result yourself beside the best example. One list of remarks back, the worst first. The first version is usually correct and dull.
- Two rounds without progress: change the method.
- Forty minutes without anything to try: stop, find the reason, cut.
- Something is blocked: commit, name what is untested, go on with the rest. Never retry in a loop.
- Add one or two things that grow out of their idea, and name them, so that they can say no.

## In parallel
One builder is the normal case. A second helps only if they share no files **and** do not queue for the same test, machine or reviewer. Each gets an own copy (git worktree), an own chat and named folders. Join one result at a time and check after each.

## Their computer is theirs
Tests open no windows, make no sound and never touch their data. Their working copy gets only joined, checked work.

## Hand over
At most ten lines: what is new, how to try it, what you added yourself, what was checked and how, **what is weak or nobody tried.** Their reaction is the next step.
