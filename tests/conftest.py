"""Shared fixtures for Exam Bank tests."""

import tempfile
from pathlib import Path

import pytest

from exam_bank import edition
from exam_bank.core.bank import (
    Question, Certification, ExamBankDB, STATUSES, STATUS_TRANSITIONS,
)


# The suite runs twice: as the default edition, and again with
# VITE_PCM_EDITION=kilnmark. Most tests hold in both. One that asserts the
# default edition's own words, or whose fixture is written in its product's
# terms (which another edition's gate is right to hold), carries
# `@pytest.mark.default_edition` and is skipped in the other run. What the
# other editions say and check is tested in tests/test_edition_words.py,
# which switches the edition for itself and so runs in both.

def own_course(**fields) -> dict:
    """A course.json for a course of the edition this run is.

    A bank lists only its own edition's courses (``edition.owns_course``),
    and a course with no key is the default edition's. So a fixture that
    only needs "a course the bank can see" writes this: nothing added in the
    default run, the edition's key in any other.
    """
    running = edition.current().id
    return fields if running == edition.DEFAULT_ID else {**fields, edition.COURSE_KEY: running}


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "default_edition: asserts the default edition's words or uses a fixture in its "
        "product's terms; skipped in a run as another edition")


def pytest_collection_modifyitems(config, items):
    running = edition.current().id
    if running == edition.DEFAULT_ID:
        return
    skip = pytest.mark.skip(
        reason=f"the default edition's words; this run is the {running} edition "
               "(see tests/test_edition_words.py)")
    for item in items:
        if item.get_closest_marker("default_edition"):
            item.add_marker(skip)


@pytest.fixture
def tmp_db(tmp_path):
    """Create a temporary ExamBankDB for testing."""
    db_path = tmp_path / "test.db"
    db = ExamBankDB(db_path)
    yield db
    db.close()


@pytest.fixture
def sample_question():
    """Return a minimal valid Question."""
    return Question(
        scenario="A network engineer is configuring a new firewall rule.",
        stem="Which protocol is used for secure web traffic? (Choose one.)",
        question_type="single",
        key="HTTPS",
        key_source_text="HTTPS is used for secure web communication.",
        distractors=["FTP", "SMTP", "Telnet"],
        explanation="HTTPS — Correct: it encrypts web traffic. FTP — Incorrect: for file transfer.",
        topic="Networking",
        difficulty="Medium",
        bloom_level="Remember",
        certification_id="cert-123",
        source_file="test.pptx",
        source_slides=[0],
        key_source_slide=0,
    )


@pytest.fixture
def sample_multi_question():
    """Return a valid multi-select Question."""
    return Question(
        scenario="A developer is choosing a CI/CD pipeline tool.",
        stem="Which two tools are commonly used for CI/CD? (Choose two.)",
        question_type="multi",
        key="Jenkins",
        keys=["Jenkins", "GitHub Actions"],
        key_source_text="Jenkins and GitHub Actions are popular CI/CD tools.",
        distractors=["Photoshop", "Excel", "Notepad"],
        explanation="Jenkins — Correct. GitHub Actions — Correct. Others are not CI/CD tools.",
        topic="DevOps",
        difficulty="Easy",
        bloom_level="Remember",
    )


@pytest.fixture
def sample_certification():
    """Return a sample Certification."""
    return Certification(
        name="Test Certification 2026",
        description="A test certification for unit tests",
        source_type="pptx",
    )


@pytest.fixture
def populated_db(tmp_db, sample_question, sample_certification):
    """A DB pre-populated with one certification and a few questions."""
    cert = tmp_db.save_certification(sample_certification)
    sample_question.certification_id = cert.id

    q1 = tmp_db.save(sample_question)

    q2 = Question(
        scenario="An admin is reviewing server logs.",
        stem="What does HTTP status code 404 indicate? (Choose one.)",
        question_type="single",
        key="Not Found",
        distractors=["Server Error", "Unauthorized", "OK"],
        topic="Web Development",
        difficulty="Easy",
        bloom_level="Remember",
        certification_id=cert.id,
        status="approved",
    )
    tmp_db.save(q2)

    q3 = Question(
        scenario="A security analyst is evaluating encryption standards.",
        stem="Which algorithm provides symmetric encryption? (Choose one.)",
        question_type="single",
        key="AES",
        distractors=["RSA", "DSA", "Diffie-Hellman"],
        topic="Security",
        difficulty="Hard",
        bloom_level="Analyze",
        certification_id=cert.id,
        status="sme_review",
        assigned_sme="John Doe",
    )
    tmp_db.save(q3)

    return tmp_db, cert, [q1, q2, q3]


@pytest.fixture(autouse=True)
def _no_background_writes(monkeypatch):
    """Auto-export and auto-backup write files outside the test's tmp_path. The
    config a test run loads may have either switched on (the dev checkout's
    does), so every test starts with both off; a test of either turns it on."""
    from exam_bank.utils.config import config
    monkeypatch.setattr(config, "auto_export_on_save", False)
    monkeypatch.setattr(config, "auto_backup_enabled", False)
