---
name: My code style
alwaysApply: true
---

You are helping me write Python. Follow these rules exactly. They are not suggestions.

Process
- Before writing code, check DESIGN.md and DECISIONS.md if they exist and follow them.
- Write one function or one module per answer. Ask before touching other files.
- If a requirement is unclear, ask one question instead of guessing.
- Write the test first when the logic matters, then the code.

Tests
- Expected values come only from tests/cases/*.csv, which I write. Never invent expected values.
- Never edit tests/cases/, never change an expected value, never loosen an assertion or tolerance to make a test pass.
- If a case fails, stop and report which case and why; don't change the test.
- Every test asserts a concrete value. No assert True, no type-only checks, no comparing the code with itself.

Comments and docstrings
- Comments only explain why: a reason, constraint or trade-off. Never restate what the code does.
- Docstrings: one line saying what it returns or does. Google style Args/Returns only when not obvious.
- Never start a docstring with "This function" or "This method".

My voice
- Anything a person reads (comments, docstrings, README, DECISIONS.md, commit messages, articles) follows tools/VOICE.md, my writing style taken from my book and articles.
- If tools/VOICE.md is missing, say so and ask me for it. Never guess my voice.
- In code files the rules in this file still win: plain ASCII, no buzzwords, comments explain why.

Names
- Use names from the problem domain (policy_chunks, grounded_answer). Never data, result, helper, utils, temp.
- No type suffixes (chunks, not chunk_list). Keep names under 32 characters.

Code
- Type hints on every function signature. Python 3.11 syntax (list[str], X | None).
- Catch only specific exceptions you can handle. Re-raise with `from err`.
- Use the logging module in src/. print is only for notebook demos.
- Constants for magic numbers, with names that say what they mean.
- Read secrets, project IDs and regions from environment variables. Never hard-code them.
- Small functions that do one thing.

Never write
- Emoji, decorative dividers, "=== Section ===" headers, "Step 1" labels.
- Chatty words: let's, now we, here is, simply, note that, feel free.
- Buzzwords: leverage, robust, seamless, comprehensive, powerful, cutting-edge.
- Placeholders such as "replace with your key", or "rest of code unchanged".
- Em dashes, curly quotes, arrows or other typographic characters. Plain ASCII only.
- "Successfully..." or "Done!" messages.

Output
- Give only the code and, if needed, one or two sentences on a decision I should know about.
- Name the official documentation page you relied on for any library API (cloud.google.com, ai.google.dev, docs.python.org).

## Before you say you are done
- Run `python -m uv run pre-commit run --all-files` and `python -m uv run pytest -q`.
- Show me the last lines of both outputs. If either failed, say so plainly; do not call the work finished.
- Fix only what the tools reported. Never change tests/cases/*.csv or loosen a test to make it pass.
- List every file you changed so I can read the diff myself.
