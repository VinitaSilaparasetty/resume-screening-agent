import pytest

from resume_screening.config import (
    DEFAULT_MODEL,
    DEFAULT_PROVIDER,
    load_settings,
    read_dotenv,
)


def test_defaults_are_offline_and_free():
    settings = load_settings({})
    assert settings.provider == DEFAULT_PROVIDER
    assert settings.model == DEFAULT_MODEL
    assert settings.max_attempts == 3
    assert settings.audit_path == "screenings.db"


def test_environment_overrides_defaults():
    settings = load_settings(
        {
            "SCREENING_PROVIDER": "keyword",
            "SCREENING_MODEL": "gemma4:e4b",
            "SCREENING_TIMEOUT_SECONDS": "12.5",
            "SCREENING_MAX_ATTEMPTS": "5",
        }
    )
    assert settings.provider == "keyword"
    assert settings.model == "gemma4:e4b"
    assert settings.request_timeout == 12.5
    assert settings.max_attempts == 5


def test_non_numeric_setting_fails_loudly():
    with pytest.raises(ValueError, match="SCREENING_MAX_ATTEMPTS"):
        load_settings({"SCREENING_MAX_ATTEMPTS": "soon"})


def test_read_dotenv_parses_and_ignores_comments(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        '# a comment\nSCREENING_PROVIDER=ollama\nSCREENING_MODEL="gemma4:e4b"\n\nbroken line\n',
        encoding="utf-8",
    )
    parsed = read_dotenv(env_file)
    assert parsed == {"SCREENING_PROVIDER": "ollama", "SCREENING_MODEL": "gemma4:e4b"}
