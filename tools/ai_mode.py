"""Ask which AI setup fits this session and configure Continue for it.

Three modes:
  1 Private, light  local qwen2.5-coder:3b only (cool, nothing leaves the laptop)
  2 Private, heavy  local gemma4:12b + qwen 3b (more accurate, slower and warmer)
  3 Public, heavy   Gemini free tier + local qwen 3b (accurate, no heat;
                    prompts go to Google, so public code only)

Private modes write a Continue config with no cloud model in it at all.
Runs automatically when VS Code opens the project (.vscode/tasks.json),
or by hand:  python tools/ai_mode.py   or   python tools/ai_mode.py --mode 2
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODE_FILE = PROJECT_ROOT / ".ai-mode"
CONTINUE_CONFIG = Path.home() / ".continue" / "config.yaml"
QWEN_SMALL = "qwen2.5-coder:3b"
GEMMA = "gemma4:12b"


@dataclass
class Mode:
    """One AI setup."""

    number: int
    name: str
    local_models: list[str]
    uses_cloud: bool
    advice: str


MODES = {
    1: Mode(1, "Private, light", [QWEN_SMALL], uses_cloud=False,
            advice="Ask for one function at a time. Close Chrome tabs you don't need."),
    2: Mode(2, "Private, heavy", [GEMMA, QWEN_SMALL], uses_cloud=False,
            advice="Gemma is slow on this laptop: use it for the hard piece, Qwen for quick questions. "
                   "Run 'ollama stop gemma4:12b' when done."),
    3: Mode(3, "Public, heavy", [QWEN_SMALL], uses_cloud=True,
            advice="Gemini sees what you send. Public project code only: never client, personal or legal material."),
}


def _ask_yes_no(question: str) -> bool:
    while True:
        answer = input(f"{question} [y/n] ").strip().lower()
        if answer in {"y", "yes", "j", "ja"}:
            return True
        if answer in {"n", "no", "nein"}:
            return False
        print("Please type y or n.")


def choose_mode() -> int:
    """Three questions, then the mode that fits."""
    print("Which AI setup for this session?\n")
    private = _ask_yes_no(
        "Will you work with anything private (client material, personal or legal documents, "
        "unpublished work, keys)?"
    )
    hard = _ask_yes_no("Is the task hard (design, debugging, several files) rather than one quick function?")
    if not private:
        return 3 if hard else 1
    if not hard:
        return 1
    warm = _ask_yes_no("Is the laptop already warm, or do you need it to stay cool?")
    return 1 if warm else 2


def _model_block(name: str, provider: str, model: str, extra: str = "") -> str:
    return (
        f"  - name: {name}\n    provider: {provider}\n    model: {model}\n"
        f"    roles: [chat, edit, apply]\n{extra}"
    )


def continue_config(mode: Mode, gemini_model: str) -> str:
    """Continue config.yaml text containing only the models this mode allows."""
    blocks = []
    if mode.uses_cloud:
        blocks.append(_model_block(
            "Gemini (cloud, public code only)", "gemini", gemini_model,
            "    apiKey: ${{ secrets.GEMINI_API_KEY }}\n",
        ))
    for model in mode.local_models:
        blocks.append(_model_block(
            f"{model} (local)", "ollama", model,
            # tool_use turns on Agent mode; keepAlive unloads the model after
            # 5 idle minutes instead of Continue's default 30 (docs.continue.dev/reference)
            "    capabilities: [tool_use]\n"
            "    defaultCompletionOptions:\n      keepAlive: 300\n",
        ))
    header = f"# Written by tools/ai_mode.py on {date.today()} for mode {mode.number}: {mode.name}.\n"
    return (
        f"{header}name: {mode.name}\nversion: 1.0.0\nschema: v1\nmodels:\n"
        + "".join(blocks)
    )


def _remembered_gemini_model() -> str:
    if MODE_FILE.exists():
        return json.loads(MODE_FILE.read_text(encoding="utf-8")).get("gemini_model", "")
    return ""


def apply_mode(mode: Mode, config_path: Path, gemini_model: str) -> None:
    """Write the Continue config (backing up a hand-made one once) and record the mode."""
    config_path.parent.mkdir(parents=True, exist_ok=True)
    if config_path.exists() and "Written by tools/ai_mode.py" not in config_path.read_text(encoding="utf-8"):
        shutil.copy2(config_path, config_path.with_suffix(".yaml.before-ai-mode"))
    config_path.write_text(continue_config(mode, gemini_model), encoding="utf-8")
    MODE_FILE.write_text(json.dumps({
        "mode": mode.number,
        "name": mode.name,
        "commit_model": QWEN_SMALL,
        "gemini_model": gemini_model,
        "set_on": str(date.today()),
    }, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Pick a mode (asked, or from --mode) and configure Continue for it."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mode", type=int, choices=sorted(MODES))
    parser.add_argument("--config", type=Path, default=CONTINUE_CONFIG, help="Continue config to write")
    args = parser.parse_args(argv)

    number = args.mode or choose_mode()
    mode = MODES[number]
    gemini_model = _remembered_gemini_model()
    if mode.uses_cloud and not gemini_model:
        gemini_model = input(
            "Gemini model ID (copy it from the models page at ai.google.dev, e.g. the current Flash model): "
        ).strip()

    apply_mode(mode, args.config, gemini_model)
    print(f"\nMode {mode.number}: {mode.name}")
    print("Models available in Continue: " + ", ".join(
        (["Gemini (cloud)"] if mode.uses_cloud else []) + [f"{m} (local)" for m in mode.local_models]
    ))
    print("Commit suggestions: always local (" + QWEN_SMALL + ")")
    print(mode.advice)
    print("Reload Continue (or restart VS Code) to pick up the change.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
