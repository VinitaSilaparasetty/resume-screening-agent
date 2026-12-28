"""Second opinion on your changes from a different local model than the one that wrote them.

A model reviewing its own output tends to approve it, so the reviewer comes
from another model family: Gemma reviews when Qwen writes (modes 1 and 3),
Qwen reviews when Gemma writes (mode 2). Only talks to Ollama on 127.0.0.1.

It reviews staged changes if there are any, otherwise your unstaged edits.
Treat what it says as leads to check, not verdicts: the tests and your own
reading of the diff decide.

Usage:  python tools/review_diff.py          (REVIEW_MODEL=... to override)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
ROOT = Path(__file__).resolve().parent.parent
MODE_FILE = ROOT / ".ai-mode"
MAX_DIFF_CHARS = 12_000
TIMEOUT_SECONDS = 600  # CPU-only laptop: a long diff can take minutes

GEMMA_REVIEWER = "gemma4:e4b"
QWEN_REVIEWER = "qwen2.5-coder:3b"

PROMPT = """You are reviewing a change to a Python project written by someone else.
Look for real problems only:
- wrong results, off-by-one errors, unhandled empty input, wrong units
- a test that would still pass if the code were wrong
- a test or expected value in tests/cases/ that was loosened or edited
- code that contradicts its own docstring or comment
- secrets, keys or personal data in the diff

For each problem write one line:  file:line - what is wrong - why it matters
Do not rewrite the code. Do not comment on style; tools already check it.
If you find nothing, reply exactly: No problems found.

Diff:
{diff}
"""


def reviewer_model() -> str:
    """REVIEW_MODEL wins; otherwise pick the family that did not write the code."""
    if os.environ.get("REVIEW_MODEL"):
        return os.environ["REVIEW_MODEL"]
    mode = 1
    if MODE_FILE.exists():
        mode = json.loads(MODE_FILE.read_text(encoding="utf-8")).get("mode", 1)
    return QWEN_REVIEWER if mode == 2 else GEMMA_REVIEWER


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True, cwd=ROOT).stdout


def changes_to_review() -> tuple[str, str]:
    """Return (which changes, diff): staged first, else unstaged."""
    exclude = ["--", ".", ":(exclude)*.lock", ":(exclude)*.ipynb"]
    staged = _git("diff", "--cached", "--unified=3", *exclude)
    if staged.strip():
        return "staged changes", staged
    return "unstaged changes", _git("diff", "--unified=3", *exclude)


def ask(model: str, prompt: str) -> str | None:
    """Send the prompt to the local Ollama server; None if it isn't reachable."""
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0},
        "keep_alive": "1m",  # unload soon after: the laptop runs hot
    }).encode()
    request = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.loads(response.read()).get("response", "")
    except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
        return None


def main() -> int:
    """Print the reviewer's findings for the current changes."""
    which, diff = changes_to_review()
    if not diff.strip():
        print("Nothing to review: no staged or unstaged changes to tracked files.")
        return 0
    truncated = len(diff) > MAX_DIFF_CHARS
    model = reviewer_model()
    print(f"Reviewing {which} with {model} (this can take a few minutes)...\n")
    answer = ask(model, PROMPT.format(diff=diff[:MAX_DIFF_CHARS]))
    if answer is None:
        print(f"No answer: start Ollama, and check the model is downloaded (ollama pull {model}).")
        return 1
    print(answer.strip())
    if truncated:
        print(f"\nOnly the first {MAX_DIFF_CHARS:,} characters were reviewed: commit in smaller steps.")
    print("\nThese are leads to check, not verdicts. Run 'Verify change' and read the diff yourself.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
