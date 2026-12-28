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
