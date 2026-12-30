"""Runtime settings, read once from the environment (12-factor).

Every tunable value has a default that keeps the library offline and free: the
keyword assessor, a local Ollama base URL and a local SQLite audit file. No
default points at a paid provider, and no key is ever read here. A deployment
overrides what it needs through environment variables; see .env.example.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PROVIDER = "ollama"
DEFAULT_MODEL = "qwen2.5-coder:3b"
DEFAULT_OLLAMA_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_BACKOFF_SECONDS = 0.5
DEFAULT_AUDIT_PATH = "screenings.db"


@dataclass(frozen=True)
class Settings:
    """Everything the service and CLI read from the environment.

    Args:
        provider: Which assessor to build: "keyword" (offline) or "ollama".
        model: The model name passed to the provider.
        ollama_base_url: Where the local Ollama server listens.
        request_timeout: Seconds to wait on one model call before giving up.
        max_attempts: How many times to try a model call, including the first.
        backoff_seconds: The first retry wait; it doubles on each later retry.
        audit_path: SQLite file the screening decisions are written to.
    """

    provider: str
    model: str
    ollama_base_url: str
    request_timeout: float
    max_attempts: int
    backoff_seconds: float
    audit_path: str


def _float_env(source: Mapping[str, str], name: str, fallback: float) -> float:
    """Read a float env var, or fall back when it is absent or not a number."""
    raw = source.get(name)
    if raw is None:
        return fallback
    try:
        return float(raw)
    except ValueError as error:
        raise ValueError(f"{name} must be a number, got {raw!r}") from error


def _int_env(source: Mapping[str, str], name: str, fallback: int) -> int:
    """Read an int env var, or fall back when it is absent or not an integer."""
    raw = source.get(name)
    if raw is None:
        return fallback
    try:
        return int(raw)
    except ValueError as error:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from error


def load_settings(source: Mapping[str, str] | None = None) -> Settings:
    """Build Settings from the given mapping, defaulting to the process env."""
    env = os.environ if source is None else source
    return Settings(
        provider=env.get("SCREENING_PROVIDER", DEFAULT_PROVIDER),
        model=env.get("SCREENING_MODEL", DEFAULT_MODEL),
        ollama_base_url=env.get("OLLAMA_BASE_URL", DEFAULT_OLLAMA_BASE_URL),
        request_timeout=_float_env(env, "SCREENING_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS),
        max_attempts=_int_env(env, "SCREENING_MAX_ATTEMPTS", DEFAULT_MAX_ATTEMPTS),
        backoff_seconds=_float_env(env, "SCREENING_BACKOFF_SECONDS", DEFAULT_BACKOFF_SECONDS),
        audit_path=env.get("SCREENING_AUDIT_PATH", DEFAULT_AUDIT_PATH),
    )


def read_dotenv(path: Path) -> dict[str, str]:
    """Parse KEY=value lines from a .env file into a dict, skipping blanks.

    Lines without an equals sign, and lines starting with '#', are ignored.
    Surrounding quotes on a value are stripped. Nothing is written to the
    process environment; the caller decides what to do with the result.
    """
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, raw = stripped.partition("=")
        values[key.strip()] = raw.strip().strip("\"'")
    return values
