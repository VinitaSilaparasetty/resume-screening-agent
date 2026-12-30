# Changelog

All notable changes are recorded here. The format follows Keep a Changelog, and
the project uses semantic versioning.

## [0.2.0] - 2026-12-29

### Added
- Ollama assessor behind the existing `ChatClient` interface, with a per-call
  timeout, bounded retries and exponential backoff, and a provider factory that
  keeps the choice configurable.
- Fallback assessor that drops to the deterministic keyword path on any model
  error, so a screen never fails because the model is unreachable.
- Input validation that turns raw job and resume JSON into typed records with
  size bounds, rejecting malformed or oversized input with a clear, field-named
  error.
- SQLite audit trail recording each decision with the redacted text the assessor
  saw, the per-criterion evidence, the score and a timestamp.
- Structured JSON logging, one object per line.
- FastAPI service with `/health` and `/screen`, as an optional `api` extra,
  alongside the existing CLI.
- Dockerfile and Docker Compose wiring the service to a local Ollama.
- GitHub Actions CI running ruff, mypy, the ai_tells checks and pytest with a
  coverage gate.
- Twelve-factor configuration through environment variables, with an expanded
  `.env.example`.

### Changed
- The CLI now validates input, selects a provider (keyword by default), logs as
  JSON and writes every run to the audit trail.

## [0.1.0] - 2026

### Added
- Initial pipeline: redaction, keyword and LLM assessors, weighted scoring and
  ranking, a CLI, spec-first case-table tests, the MIT license and PyPI
  packaging.
