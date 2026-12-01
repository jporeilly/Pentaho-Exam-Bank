"""Hand-issued course accreditations: which courses can award one."""

import json

import pytest
from fastapi.testclient import TestClient

from exam_bank.api.app import app
from exam_bank.utils.config import config


def _course(root, slug, body):
    (root / slug).mkdir(parents=True)
    (root / slug / "course.json").write_text(json.dumps(body), encoding="utf-8")


@pytest.fixture
def courses(tmp_path, monkeypatch):
    root = tmp_path / "courses"
    cert = {
        "title": "Formal Title - Practitioner",
        "topics": ["One", "Two"],
        "validYears": 2,
        "signatory": {"name": "Cameron Fortier", "title": "President"},
        "watermark": "PENTAHO",
    }
    _course(root, "b-awards", {"title": "B Course", "level": {"number": 1},
                               "completionCertificate": cert})
    _course(root, "a-no-award", {"title": "A Course"})
    _course(root, "_template", {"title": "Template", "completionCertificate": cert})
    (root / "c-broken").mkdir()
    (root / "c-broken" / "course.json").write_text("{not json", encoding="utf-8")
    # A BOM, as a Windows editor saves it: read like every other course file.
    (root / "d-bom").mkdir()
    (root / "d-bom" / "course.json").write_text(
        json.dumps({"title": "D Course", "completionCertificate": {"title": "D"}}),
        encoding="utf-8-sig")
    monkeypatch.setattr(config, "pcm_courses_dir", str(root))
    return root


def test_lists_only_courses_that_award_one(courses):
    body = TestClient(app).get("/api/accreditations/courses").json()
    assert [c["slug"] for c in body] == ["b-awards", "d-bom"]
    first = body[0]
    assert first["title"] == "B Course"
    assert first["level"] == 1
    # The block is passed through whole: the signatory comes from the
    # course.json as it stands now, never from a copy in this app.
    assert first["certificate"]["signatory"]["name"] == "Cameron Fortier"
    assert body[1]["level"] is None


def test_no_courses_directory_is_a_409(monkeypatch):
    monkeypatch.setattr(config, "pcm_courses_dir", "")
    assert TestClient(app).get("/api/accreditations/courses").status_code == 409
