import json

from resume_screening.cli import main


def test_cli_ranks_and_prints(tmp_path, capsys):
    job = tmp_path / "job.json"
    job.write_text(
        json.dumps(
            {"title": "ML", "criteria": [{"name": "python", "weight": 1, "keywords": ["python"]}]}
        ),
        encoding="utf-8",
    )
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

    code = main([str(job), str(resumes)])
    out = capsys.readouterr().out
    assert code == 0
    assert "1. A" in out
    assert "2. B" in out
