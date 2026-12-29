import json

from resume_screening.audit import AuditStore
from resume_screening.cli import main


def _write_job(path):
    path.write_text(
        json.dumps(
            {"title": "ML", "criteria": [{"name": "python", "weight": 1, "keywords": ["python"]}]}
        ),
        encoding="utf-8",
    )


def test_cli_ranks_and_prints(tmp_path, capsys):
    job = tmp_path / "job.json"
    _write_job(job)
    resumes = tmp_path / "resumes.json"
    resumes.write_text(
        json.dumps(
            [
                {"candidate_id": "A", "text": "Python expert."},
                {"candidate_id": "B", "text": "No match here."},
            ]
        ),
        encoding="utf-8",
    )
    audit = tmp_path / "audit.db"

    code = main([str(job), str(resumes), "--audit", str(audit)])
    out = capsys.readouterr().out
    assert code == 0
    assert "1. A" in out
    assert "2. B" in out
    assert AuditStore(str(audit)).for_candidate("A")[0].score == 1.0


def test_cli_reports_malformed_job(tmp_path, capsys):
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"title": "ML"}), encoding="utf-8")
    resumes = tmp_path / "resumes.json"
    resumes.write_text(json.dumps([]), encoding="utf-8")

    code = main([str(job), str(resumes), "--audit", str(tmp_path / "a.db")])
    err = capsys.readouterr().err
    assert code == 2
    assert "criteria" in err


def test_cli_reports_broken_json(tmp_path, capsys):
    job = tmp_path / "job.json"
    job.write_text("{not json", encoding="utf-8")
    resumes = tmp_path / "resumes.json"
    resumes.write_text(json.dumps([]), encoding="utf-8")

    code = main([str(job), str(resumes), "--audit", str(tmp_path / "a.db")])
    assert code == 2
    assert "input error" in capsys.readouterr().err
