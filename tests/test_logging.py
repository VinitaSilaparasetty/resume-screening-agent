import io
import json
import logging

from resume_screening.logging_setup import configure_logging


def test_emits_one_json_object_with_structured_fields():
    stream = io.StringIO()
    configure_logging(level="INFO", stream=stream)
    logging.getLogger("resume_screening.pipeline").info(
        "screened pool", extra={"fields": {"candidates": 3, "provider": "keyword"}}
    )
    record = json.loads(stream.getvalue().strip())
    assert record["message"] == "screened pool"
    assert record["level"] == "INFO"
    assert record["candidates"] == 3
    assert record["provider"] == "keyword"


def test_includes_logger_name_level_and_timestamp():
    stream = io.StringIO()
    configure_logging(stream=stream)
    logging.getLogger("resume_screening.audit").warning("model fallback used")
    record = json.loads(stream.getvalue().strip())
    assert record["logger"] == "resume_screening.audit"
    assert record["level"] == "WARNING"
    assert record["time"].endswith("+00:00")
