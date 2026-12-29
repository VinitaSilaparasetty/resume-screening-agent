# Resume screening agent

An agentic resume screener. It masks a candidate's identifying details, judges
the resume against each job criterion with cited evidence, then scores and ranks
the pool. The design keeps protected-attribute signals out of the decision and
leaves an evidence trail a reviewer can audit.

## Why
Resume screening is where hiring bias and ungrounded judgement do real harm. Two
choices answer that: redaction runs before any assessment, and every verdict has
to quote the resume. An unreadable or missing answer falls back to "not met", so
noise can never inflate a score.

## How it works
1. Redact: mask emails, links, phone numbers and the candidate's name.
2. Assess: judge each criterion as met, partial or not met, with evidence. The
   offline `KeywordAssessor` needs no network. `LlmAssessor` sends the work to a
   language model through a small `ChatClient` interface you supply.
3. Score: a weighted share of the criteria met, between 0 and 1.
4. Rank: best first, with any candidate missing a required criterion placed last.

## Run it
    uv sync
    uv run resume-screen examples/job.json examples/resumes.json

Or install it and call the command directly:

    pip install resume-screening-agent
    resume-screen job.json resumes.json

![Example run: three candidates ranked, the third disqualified for a missing required criterion](assets/demo.svg)

The three bundled candidates rank 90%, 70% and 0%. The last is disqualified
because a required criterion is unmet, so it sorts to the bottom rather than
competing on its other matches.

## Model-backed screening
Implement `ChatClient.complete(prompt)` with your provider's client and pass
`LlmAssessor(client)` to `screen_pool`. Read the key from the environment; see
`.env.example`.

## Limitations
- Redaction is pattern-based, a floor rather than a trained model: a free-text
  mention of a protected attribute still needs human review.
- `KeywordAssessor` cannot read phrasing that avoids the terms; it is a baseline
  for offline runs and tests, not the model.
- Scores rank candidates for a person to review. They do not decide hiring.

## Development
Developed 2025, open sourced 2026. The tests in `tests/cases/` are the
specification: the expected answers come first, the code matches them. The checks
in `tools/` keep the code consistent. Run `uv run pytest`.
