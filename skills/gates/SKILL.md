---
name: gates
description: Turns a mistake that came back into something that cannot be made and a light script that finds it. Use when the same kind of mistake appears twice, a written rule is ignored, somebody asks for tests or checks, or checks have become slow.
---

# A rule in prose is a wish, a gate is a law

The first time, repair it. When it returns:

1. **Find the cause** and say it in one sentence.
2. **Make it impossible** where that is cheap: one helper, one type, one format, one way through which everything is made.
3. **Write a light check** for the rest. It reads files and answers in seconds. Start the program only for what no file can show.
4. **Prove it with `--self-test`:** plant the mistake in a good example, it must be found, and the good example must stay silent. A check that never failed proves nothing.
5. **Add one row** to `tools/checks.json`: command, files it answers for, advice in plain words.
6. **Search the whole project** for the same mistake. Old cases are a list that only gets shorter.
7. **Delete the sentence** the check replaces.

| Question | Who answers |
|---|---|
| Is it whole, do names, links and formats agree? | script over files |
| Does it work, also the clumsy way and after a restart? | one test that does it, when its files changed |
| Does it look right, is it clear, is it good? | eyes, see `fresh-eyes` |

- `python tools/check.py` names all failures at once. Keep it under a minute. Slow rows get `"when": "touched"` and run with `--since <tag>`.
- Repair the cause, never the limit. If you changed a check to get it green, say so.
- More check than product in a step means the step went wrong. Never `--no-verify`.
