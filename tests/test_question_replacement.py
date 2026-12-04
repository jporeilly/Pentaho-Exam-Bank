"""Replacing a question that is too like another with a NEW question."""

import json

import pytest
from fastapi.testclient import TestClient

from exam_bank.api import deps
from exam_bank.api.app import app
from exam_bank.api.routers import questions as qroutes
from exam_bank.core import question_replacement as qr
from exam_bank.core import similarity
from exam_bank.core.bank import Certification, ExamBankDB, Question
from exam_bank.core.grounding import Grounding


def q(qid, stem, *, scenario="", key="k", distractors=("w1", "w2", "w3"), **kw):
    return Question(id=qid, stem=stem, scenario=scenario, key=key,
                    distractors=list(distractors), **kw)


TOPICS = ["kafka offsets commit", "mondrian schema cube", "metadata concept mask",
          "cda datasource cache", "report band group header", "rjava libjri native",
          "mqtt retained will", "rabbitmq exchange binding", "ollama keep_alive model",
          "spoon preview hop", "carte server slave", "pentaho server port"]


def exam():
    filler = [q(f"f{i}", f"What about {TOPICS[i]} number {i}?", key=f"answer {i}")
              for i in range(len(TOPICS))]
    old = q("x-m1-q1", "Which redirect URI must the app registration list for Entra sign in?",
            scenario="An Entra ID app registration for the Pentaho Server.",
            key="https://host/pentaho/login/oauth2/code/entra", difficulty="Hard",
            bloom_level="Apply", topic="Entra ID", status="approved")
    twin = q("x-m1-q2", "Which redirect URI must change before Entra ID accepts the app registration?",
             scenario="An Entra ID app registration for the Pentaho Server.",
             key="https://host/pentaho/login/oauth2/code/entra")
    return old, twin, [old, twin, *filler]


def fake_generate(stems):
    """A stand-in model: hands back the next stem each call, and records what it was told."""
    calls = []

    def generate(**kw):
        calls.append(kw)
        stem = stems[min(len(calls) - 1, len(stems) - 1)]
        return [Question(stem=stem, scenario="", key="A fresh answer about group claims",
                         distractors=["d1", "d2", "d3"], explanation="Because.",
                         question_type="single", tags=["new"])]

    generate.calls = calls
    return generate


def test_the_old_pair_is_over_the_line():
    old, twin, qs = exam()
    near = similarity.nearest_to(old, [x for x in qs if x is not old])
    assert near["id"] == twin.id
    assert similarity.needs_replacing(near["score"])


def test_a_distinct_new_question_is_taken_first_time_and_keeps_the_slot():
    old, _twin, qs = exam()
    gen = fake_generate(["Which group claim maps a directory group to a Pentaho role?"])
    made = qr.replace_question(old, qs, "course text", generate=gen, model="m", base_url="u")

    assert made.distinct and made.attempts == 1
    p = made.proposed
    # New content...
    assert p.stem.startswith("Which group claim")
    assert p.key == "A fresh answer about group claims"
    assert p.scenario == ""
    # ...in the same slot.
    assert (p.id, p.topic, p.difficulty, p.bloom_level, p.status) == (
        old.id, old.topic, old.difficulty, old.bloom_level, old.status)
    assert made.like_old < 35 and made.nearest["score"] < 35
    # Asked for one question of the old shape, at the old level.
    kw = gen.calls[0]
    assert (kw["num_questions"], kw["num_keys"], kw["num_distractors"]) == (1, 1, 3)
    assert (kw["difficulty"], kw["bloom_level"]) == ("Hard", "Apply")
    # Told what not to repeat: the old question and every other one in the exam.
    told = kw["custom_instructions"]
    assert "completely new" in told and old.stem in told
    assert all(x.stem in told for x in qs if x.id != old.id)


def test_a_reworded_copy_is_refused_and_the_model_asked_again():
    old, _twin, qs = exam()
    reworded = "Which redirect URI must the app registration list so Entra sign in works?"
    gen = fake_generate([reworded, "Which group claim maps a directory group to a Pentaho role?"])
    made = qr.replace_question(old, qs, "course text", generate=gen, model="m", base_url="u")

    assert made.attempts == 2 and made.distinct
    assert made.tried[0]["likeOld"] >= 35
    # The second call was told about the first attempt.
    assert reworded in gen.calls[1]["custom_instructions"]


def test_when_every_attempt_is_too_close_the_least_close_is_returned_and_marked():
    old, _twin, qs = exam()
    gen = fake_generate([old.stem])
    made = qr.replace_question(old, qs, "course text", generate=gen, model="m", base_url="u",
                               max_attempts=2)
    assert made.attempts == 2 and not made.distinct


def test_no_usable_question_at_all_is_none():
    old, _twin, qs = exam()
    made = qr.replace_question(old, qs, "t", generate=lambda **kw: [], model="m", base_url="u")
    assert made is None


# --- The API ----------------------------------------------------------------

@pytest.fixture
def client(tmp_path, monkeypatch):
    path = tmp_path / "bank.db"
    db = ExamBankDB(path)
    cert = Certification(name="Auth", source_type="pcm", source_ref="auth")
    db.save_certification(cert)
    old, twin, qs = exam()
    for i, x in enumerate(qs):
        x.certification_id = cert.id
        x.pool_order = i
        db.save(x)
    db.close()

    def override():
        d = ExamBankDB(path)
        try:
            yield d
        finally:
            d.close()

    app.dependency_overrides[deps.get_db] = override
    monkeypatch.setattr(qroutes, "_ai_model", lambda: "test-model")
    monkeypatch.setattr(qroutes, "_grounding",
                        lambda db, q: Grounding(text="Entra group claims.", label="Entra lab"))
    monkeypatch.setattr(qroutes.question_generation, "generate_questions",
                        fake_generate(["Which group claim maps a directory group to a Pentaho role?"]))
    yield TestClient(app), path
    app.dependency_overrides.clear()


def test_propose_writes_nothing_and_says_how_alike(client):
    c, path = client
    body = c.post("/api/questions/x-m1-q1/ai/replace").json()
    assert body["before"]["id"] == "x-m1-q2" and body["before"]["score"] >= 35
    assert body["distinct"] and body["replaceAt"] == 35
    assert body["proposed"]["id"] == "x-m1-q1"
    assert body["proposed"]["stem"].startswith("Which group claim")
    assert body["groundedOn"] == "Entra lab"
    db = ExamBankDB(path)
    assert db.get("x-m1-q1").stem.startswith("Which redirect URI")
    db.close()


def test_accept_saves_it_and_sends_it_to_review(client):
    c, path = client
    original = c.get("/api/questions/x-m1-q1").json()
    body = c.post("/api/questions/x-m1-q1/ai/replace").json()
    saved = c.post("/api/questions/x-m1-q1/ai/replace/accept", json={
        "original": original, "proposed": body["proposed"],
        "nearest_id": body["before"]["id"], "nearest_score": body["before"]["score"],
    })
    assert saved.status_code == 200, saved.text
    q = saved.json()
    assert q["stem"].startswith("Which group claim")
    assert q["status"] == "sme_review"
    history = q["review_history"] if isinstance(q["review_history"], list) else json.loads(q["review_history"])
    assert "Replaced with a new question" in history[-1]["comment"]
    assert "x-m1-q2" in history[-1]["comment"]
    # The report no longer offers it.
    db = ExamBankDB(path)
    others = [x for x in db.search(limit=100) if x.id != "x-m1-q1"]
    assert not similarity.needs_replacing(similarity.nearest_to(db.get("x-m1-q1"), others)["score"])
    db.close()


def test_accept_refuses_a_question_edited_meanwhile(client):
    c, _path = client
    original = c.get("/api/questions/x-m1-q1").json()
    body = c.post("/api/questions/x-m1-q1/ai/replace").json()
    c.put("/api/questions/x-m1-q1", json={"explanation": "Edited by hand.", "editor": "me"})
    r = c.post("/api/questions/x-m1-q1/ai/replace/accept",
               json={"original": original, "proposed": body["proposed"]})
    assert r.status_code == 409
