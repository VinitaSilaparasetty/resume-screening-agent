from dataclasses import replace

from fastapi.testclient import TestClient

from resume_screening.api import create_app
from resume_screening.assessor import KeywordAssessor
from resume_screening.audit import AuditStore
from resume_screening.config import load_settings

JOB = {"title": "ML", "criteria": [{"name": "python", "weight": 1, "keywords": ["python"]}]}


def _client(tmp_path):
    settings = replace(load_settings({}), provider="keyword")
    store = AuditStore(str(tmp_path / "api.db"))
    app = create_app(settings=settings, store=store, assessor=KeywordAssessor())
    return TestClient(app), store


def test_health_reports_provider(tmp_path):
    client, _ = _client(tmp_path)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "provider": "keyword"}


def test_screen_ranks_and_records(tmp_path):
    client, store = _client(tmp_path)
    body = {
        "job": JOB,
        "resumes": [
            {"candidate_id": "A", "text": "Python expert."},
            {"candidate_id": "B", "text": "nothing relevant"},
        ],
    }
    response = client.post("/screen", json=body)
    assert response.status_code == 200
    payload = response.json()
    assert [c["candidate_id"] for c in payload["ranking"]] == ["A", "B"]
    assert payload["ranking"][0]["score"] == 1.0
    assert store.for_candidate("A")[0].score == 1.0


def test_screen_rejects_empty_criteria(tmp_path):
    client, _ = _client(tmp_path)
    body = {"job": {"title": "ML", "criteria": []}, "resumes": []}
    response = client.post("/screen", json=body)
    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "criteria"
