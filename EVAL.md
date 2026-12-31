# Evaluation

This project claims fairness and auditability by design. A claim like that is
worth nothing without numbers behind it. This file is the specification for how
the screener is measured, written before the harness so the harness has to match
it rather than the other way round.

The evaluation runs offline with the deterministic `KeywordAssessor`, so anyone
who clones the repo gets the same numbers with no API key. Run it with:

    uv run python -m eval.run_eval

The run prints a report and writes `eval/RESULTS.md`.

## What is measured, and why

Three things matter for a screener that is meant to be fair and auditable. Each
has its own metric and its own gold data.

### 1. Redaction coverage

Redaction is the first fairness layer: the assessor must never see a name or
contact detail. The metric is how much of the planted identifying information
the redactor actually masks.

- Recall: the share of hand-marked PII items that end up masked. The target is
  1.0. A single leaked email or name is a fairness failure, not a rounding error.
- Over-masking: how many non-PII tokens are masked by mistake. `DECISIONS.md`
  records that the phone pattern is deliberately broad, because a masked order
  number is a smaller harm than a leaked contact detail. This number says how
  often that trade-off fires, so the cost is visible rather than hidden.

Why is it important? If redaction leaks, every downstream fairness guarantee is
built on sand.

Gold data: `eval/data/redaction_cases.json`. Each case is a resume with the exact
PII strings that must be masked, marked by hand.

### 2. Counterfactual fairness (score invariance under identity swap)

This is the headline. Take one set of qualifications and attach it to several
different identities: different names coded to different genders and ethnic
backgrounds, different contact details. The qualifications do not change, so the
score must not change either. This is counterfactual fairness: swap the protected
attribute, hold everything else, and the decision stays put.

- Score drift: for each group of identity variants that share a body, the
  difference between the highest and lowest score. The expected value is 0.0 for
  every group. Any drift means an identity signal reached the verdict, which
  points straight back at a redaction gap.

Why is it important? It is the difference between saying the design is fair and
showing it. The expected answer here is not a human judgement call. It is zero,
by construction, so a non-zero result is an unambiguous bug.

Gold data: `eval/data/fairness_pool.json`. Base bodies, each paired with a list
of identities. The expected drift is 0.0 and is fixed by the design, not labelled.

### 3. Assessor verdict accuracy

The offline assessor matches keywords. Its own docstring admits it "cannot read a
phrasing that avoids the terms." This metric puts a number on that limit instead
of leaving it as a caveat.

- Verdict accuracy: for each (resume, criterion) pair, does the assessor's status
  (met, partial, not_met) match the status a human reader assigned? Reported as a
  share, with the misses broken out so the paraphrase blind spot is visible.
- Ranking agreement: on the same labelled pool, does the final order match the
  order a human would give? Reported as pairwise agreement and top choice correct.

Why is it important? A portfolio screener that only ever reports its best case is
not honest. This number is expected to be below 1.0, and that is the point: it
shows exactly where a language model assessor earns its keep.

Gold data: `eval/data/labelled_pool.json`. A job, a pool of resumes, and for each
one a hand-assigned status per criterion plus a hand-given rank.

## Who owns the gold answers

Per `tools/TESTING.md`, I decide what correct means and the code only implements
it. That rule holds here.

- The metric formulas (recall, drift, accuracy, pairwise agreement) are plain
  arithmetic. Each one has a hand-written case table in `tests/cases/` that fixes
  the expected output by hand, and `tests/test_eval_metrics.py` checks the code
  against it. The harness cannot grade its own arithmetic.
- The fixture gold is data I can audit and change. The redaction PII marks and
  the invariance target of 0.0 are objective: the PII is what I planted, and the
  drift target follows from the design. The per-criterion statuses and ranks in
  the labelled pool are my reading of each resume. They are open to review and
  live in their own file so they can be corrected without touching code.

The resumes are fictional, written for this evaluation. They are not real people
and carry no real contact details.

## Limitations of this evaluation

- The pools are small and hand-built, so the numbers describe this set, not
  hiring at large. They are a floor the code must clear on every change, not a
  benchmark against industry data.
- Verdict accuracy is measured only for the offline assessor. A model-backed run
  would need its own gold and its own cost and latency numbers.
- Redaction is measured on patterned PII (emails, links, phones, names). Free
  text that reveals identity in prose is out of scope and still needs human
  review, as `redaction.py` says.
