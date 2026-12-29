# Decisions

- Score is a weighted average of per-criterion credit: met 1.0, partial 0.5, not
  met 0.0, divided by total weight. Partial earns half so a near miss outranks a
  blank. Confirm this separation matches how you want candidates ordered; the
  expected answers in tests/cases/scoring.csv follow from it.
- No criteria, or weights summing to zero, scores 0.0 rather than raising. An
  empty job spec is a caller mistake to surface in review, not a crash.
- A required criterion that is not met disqualifies the candidate but still
  scores, so a reviewer sees why rather than a candidate silently vanishing.
- Redaction runs before the assessor, never after. The model must not see the
  name even once, so it cannot anchor on it.
- Unparseable model replies fall back to not met, so a garbled answer cannot
  raise a score. Over-redaction (a masked order number) is a smaller harm than a
  leaked contact detail, so the phone pattern is deliberately broad.
- Model resilience is split by layer. The client owns the per-call timeout,
  the bounded retries and the exponential backoff. The fallback assessor drops
  to the keyword path on any model error, so a screen never fails because the
  model is down. A reply that arrived but is unreadable stays the LlmAssessor's
  concern and still defaults to not met. Each layer handles one kind of failure.
- The default provider differs by entry point on purpose. The CLI defaults to
  the offline keyword assessor so a run is deterministic and needs no network.
  The service and factory default to ollama (set in Compose) with automatic
  keyword fallback. No paid provider is wired in by default, and an unknown
  provider name is refused rather than guessed.
- The audit trail is SQLite from the standard library, one row per decision.
  It stores the redacted text the assessor actually saw, so the trail matches
  the decision; redaction is computed once per candidate and both scored and
  recorded from the same text. SQLite over JSONL for the sake of querying by
  candidate or recency without taking on a dependency.
- External input is validated at the edge into typed records with explicit
  size bounds (criteria count, pool size, resume length). Bad input raises
  InvalidInputError naming the field; the CLI and API turn that into a clear
  error rather than crashing part-way through a screen.
- The REST service is an optional `api` extra, so the core library and the CLI
  stay dependency-free. It is wired through plain arguments, so a test drives
  the real endpoints against a deterministic assessor and a temporary store
  with no network.
