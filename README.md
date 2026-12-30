# Resume screening agent

An agentic resume screener. It masks a candidate's identifying details, judges
the resume against each job criterion with cited evidence, scores and ranks the
pool, and writes every decision to an audit trail a reviewer can read back. The
design keeps protected-attribute signals out of the decision and leaves a record
of what each verdict rested on.

This repository is production-grade software: typed, validated, tested, logged,
audited, containerised and served over an API. It is not a deployed or validated
product. The scores rank candidates for a person to review; they do not decide
hiring, and the fairness guardrails here are a floor, not a guarantee. See
[Limitations](#limitations).

## Why
Resume screening is where hiring bias and ungrounded judgement do real harm. Two
choices answer that: redaction runs before any assessment, and every verdict has
to quote the resume. An unreadable or missing answer falls back to "not met", so
noise cannot inflate a score. A model that is slow or unreachable falls back to
the deterministic keyword path, so the screen degrades rather than failing.

## How it works
1. Validate: reject malformed or oversized input with a clear, field-named error
   before anything runs.
2. Redact: mask emails, links, phone numbers and the candidate's name.
3. Assess: judge each criterion as met, partial or not met, with evidence. The
   offline `KeywordAssessor` needs no network. The Ollama assessor sends the work
   to a local model and falls back to the keyword path on any error.
4. Score and rank: a weighted share of the criteria met, between 0 and 1, best
   first, with any candidate missing a required criterion placed last.
5. Record: write the decision, with the redacted text the assessor saw, to the
   audit trail.

## Run the CLI
    uv sync
    uv run resume-screen examples/job.json examples/resumes.json

Or install it and call the command directly:

    pip install resume-screening-agent
    resume-screen job.json resumes.json

![Example run: three candidates ranked, the third disqualified for a missing required criterion](assets/demo.svg)

The three bundled candidates rank 90%, 70% and 0%. The last is disqualified
because a required criterion is unmet, so it sorts to the bottom rather than
competing on its other matches. The CLI uses the offline keyword assessor by
default, so the run is deterministic and needs no network.

## Model-backed screening
The assessor is provider-agnostic: a provider is a small `ChatClient` behind one
interface. A local Ollama client is included as the reference, with a per-call
timeout, bounded retries and exponential backoff. Choose it with a flag or the
environment:

    SCREENING_PROVIDER=ollama resume-screen job.json resumes.json

If the model is unreachable or answers nothing usable, screening falls back to
the keyword path for that criterion. No paid provider is wired in by default; to
add one (for example Vertex AI or Claude), implement `ChatClient.complete` and
select it in the factory. A paid provider costs money to run, so it is never the
default.

## The REST service
Install the optional service extra and run it with uvicorn:

    uv sync --extra api
    uv run uvicorn resume_screening.api:create_app --factory

- `GET /health` reports that the service is up and which provider it uses.
- `POST /screen` takes a job and a list of resumes, validates them, screens the
  pool, records every decision and returns the ranking.

The core library and the CLI need none of the service dependencies.

## Docker
`docker compose up` builds the service and starts a local Ollama beside it. Pull
the model once:

    docker compose exec ollama ollama pull qwen2.5-coder:3b

Until the model is pulled, the service still answers: it falls back to the
keyword path when the model is unreachable.

## Configuration
Every setting has a safe default, so an empty environment runs offline and free.
Settings are read from the environment (twelve-factor); copy `.env.example` to
`.env` for local overrides.

| Variable | Default | Purpose |
|---|---|---|
| `SCREENING_PROVIDER` | `ollama` (service), `keyword` (CLI) | assessor to build |
| `SCREENING_MODEL` | `qwen2.5-coder:3b` | model name for the provider |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | local Ollama server |
| `SCREENING_TIMEOUT_SECONDS` | `30` | one model call's time budget |
| `SCREENING_MAX_ATTEMPTS` | `3` | attempts per call, including the first |
| `SCREENING_BACKOFF_SECONDS` | `0.5` | first retry wait; doubles each retry |
| `SCREENING_AUDIT_PATH` | `screenings.db` | SQLite audit file |

## Audit trail
Each screen writes one SQLite row: when it ran, the candidate, the job, the
redacted text the assessor saw, the score, whether a required criterion
disqualified the candidate, and the per-criterion evidence. The store reads back
recent decisions and a single candidate's history, so a reviewer can see what a
verdict rested on.

## Limitations
- Redaction is pattern-based, a floor rather than a trained model. It masks
  emails, links, phone numbers and given names; a free-text mention of a
  protected attribute (a place of birth, a graduation year, a photo caption)
  passes through and still needs human review before the text is trusted.
- `KeywordAssessor` cannot read phrasing that avoids the terms; it is a baseline
  for offline runs and tests, not the model.
- A language model's verdicts are not validated here against any labelled set.
  A small local model in particular is a baseline, and its judgement can be
  wrong in either direction.
- Scores rank candidates for a person to review. They do not decide hiring, and
  no metric, benchmark or accuracy figure is claimed anywhere in this project.

## Development
Developed 2025, open sourced 2026. The tests in `tests/cases/` are the
specification: the expected answers come first, the code matches them. The checks
in `tools/` keep the code consistent, and CI runs them on every push. Run
`uv run pytest`. See [DECISIONS.md](DECISIONS.md) for the design and
[CHANGELOG.md](CHANGELOG.md) for the history.
