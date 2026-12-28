from resume_screening.redaction import REDACTED, redact


def test_masks_email_phone_and_links():
    out = redact("Email jo@example.com phone +1 5550100199 site https://github.com/x")
    assert "jo@example.com" not in out
    assert "5550100199" not in out
    assert "https://github.com/x" not in out
    assert REDACTED in out


def test_masks_given_name_whole_word_only():
    out = redact("Priya led the team. Priyanka is a different person.", names=("Priya Menon",))
    assert "Priya led" not in out
    assert "Priyanka is a different person." in out


def test_keeps_non_identifying_text():
    out = redact("Built an agentic RAG pipeline on Vertex AI.")
    assert "agentic RAG pipeline" in out


def test_short_name_token_is_left_alone():
    out = redact("Al joined in May.", names=("Al",))
    assert "Al joined" in out
