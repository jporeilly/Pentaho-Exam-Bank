"""The back end's words and checks, per edition.

Three promises, each with its test here:

1. **The default edition says exactly what it said before the switch.**
   Every prompt and every edition-worded message is compared, to the byte,
   with ``tests/fixtures/default_edition_texts.json``, written from the code
   as it was at commit 699572c.
2. **No other edition names another product or uses its terms.** The same
   texts, as the Kilnmark edition, are searched for every one of its
   forbidden words, for an em dash and for an American spelling. And the gate
   holds a question that uses one.
3. **The number of lines that name the default product only goes down.**

Each test switches the edition for itself, so all of them run in both runs of
the suite (the default edition's, and ``VITE_PCM_EDITION=kilnmark``).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from exam_bank import edition
from exam_bank.core import chat as chat_core
from exam_bank.core import course_filing, docs_check, mcp_client, question_gate, report, words
from exam_bank.core import generation_prompts as gp
from exam_bank.core import grounding as grounding_mod
from exam_bank.core import writing_style
from exam_bank.core.bank import Certification, ExamBankDB, Question
from exam_bank.core.exporter import pcm_exam_items
from exam_bank.core.pcm_reader import load_pcm_course
from exam_bank.utils.config import config

from . import edition_texts
from .test_edition import as_edition  # noqa: F401  (a fixture)

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "fixtures" / "default_edition_texts.json"
EM_DASH = "\u2014"


@pytest.fixture
def default_edition(as_edition, monkeypatch):  # noqa: F811
    ed = as_edition("pentaho")
    monkeypatch.setattr(config, "docs_mcp_enabled", True)
    monkeypatch.setattr(config, "docs_mcp_url", ed.docs_url)
    return ed


@pytest.fixture
def kilnmark(as_edition, monkeypatch):  # noqa: F811
    """A Kilnmark bank as it starts: no documentation server, the switch off."""
    ed = as_edition("kilnmark")
    monkeypatch.setattr(config, "docs_mcp_enabled", False)
    monkeypatch.setattr(config, "docs_mcp_url", "")
    return ed


def whole_word(words_: tuple) -> re.Pattern:
    longest_first = sorted(words_, key=len, reverse=True)
    any_of = "|".join(r"\s+".join(map(re.escape, w.split())) for w in longest_first)
    return re.compile(rf"(?<!\w)(?:{any_of})(?!\w)", re.IGNORECASE)


def _q(**fields) -> Question:
    base = dict(id="q-1", scenario="A team loads orders every night.",
                stem="What does a quality gate do with a row that fails?", question_type="single",
                key="It sets the row aside.",
                distractors=["It deletes the row.", "It writes the row twice.", "It renames the row."],
                explanation="A quality gate **sets aside** a row that fails its rules.")
    base.update(fields)
    return Question(**base)


# ── 1. The default edition is unchanged, to the byte ────────────────

def test_the_default_editions_prompts_and_messages_are_what_they_were(default_edition):
    want = json.loads(GOLDEN.read_text(encoding="utf-8"))
    got = edition_texts.collect()

    assert set(got) == set(want)
    changed = [name for name in want if got[name] != want[name]]
    assert changed == [], f"the default edition's text changed: {changed}"


def test_the_golden_file_holds_the_prompts_that_name_the_product():
    # The comparison above is only worth something if the file really is the
    # old text: these are the product's words it must still hold.
    want = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert "a Pentaho subject matter expert" in want["generation_prompts.REWRITE_SYSTEM_PROMPT"]
    assert "Arrows are\n    for PDI steps only." in want["generation_prompts.EXPLANATION_RULES"]
    assert "`kettle.properties`" in want["generation_prompts.WRITING_RULES"]
    assert "American spelling (normalize, behavior, color)" in want["generation_prompts.WRITING_RULES"]
    assert "Pentaho Data Integration (PDI)" in want["generation_prompts.GENERATION_SYSTEM_PROMPT"]
    assert "docs.pentaho.com" in want["chat.SYSTEM"]
    assert f"Pentaho documentation {EM_DASH} Ports" in want["chat.build_messages"]
    assert want["report.level.2"] == "Specialty"
    assert len(want) >= 50


def test_the_rules_follow_the_edition_while_the_process_runs(as_edition):  # noqa: F811
    # Read at the time of use, never frozen by an import: the same module
    # attribute gives each edition its own text.
    as_edition("pentaho")
    assert "a Pentaho subject matter expert" in gp.REWRITE_SYSTEM_PROMPT
    as_edition("kilnmark")
    assert "a Kilnmark subject matter expert" in gp.REWRITE_SYSTEM_PROMPT
    assert gp.WRITING_RULES in gp.GENERATION_SYSTEM_PROMPT
    with pytest.raises(AttributeError):
        gp.NO_SUCH_RULE


# ── 2. Kilnmark never names another product ─────────────────────────

# Words of the rules that are American spellings. "Analyze" is not one of
# them here: it is a Bloom level, a name the bank stores and every edition
# shows as it is.
AMERICAN = re.compile(
    r"\b(?!(?:size|sized|sizes|resize|prize|seize|Analyze)\b)\w+(?:iz(?:e|es|ed|ing|ation|ations)|yz(?:e|es|ed|ing))\b"
    r"|\b(?:color|colors|behavior|behaviors|neighbor\w*|catalog|catalogs|center|favor\w*|labeled|canceled)\b"
)


def test_no_kilnmark_prompt_or_message_names_another_product(kilnmark):
    forbidden = whole_word(edition.KILNMARK.forbidden_words)
    texts = edition_texts.collect()

    assert len(texts) >= 50
    for name, text in texts.items():
        found = sorted({m.group(0) for m in forbidden.finditer(text)})
        assert found == [], f"{name} uses {found}"
        assert EM_DASH not in text, f"{name} has an em dash"
        assert not re.search(r"(?i)\bcertificates?\b", text), f"{name} says certificate"
        american = sorted(set(AMERICAN.findall(text)))
        assert american == [], f"{name} has American spelling: {american}"


def test_the_leak_check_can_fail(kilnmark):
    # The pattern the test above trusts, shown to find each forbidden word
    # as a whole word in any case, and to leave words that only hold one.
    forbidden = whole_word(edition.KILNMARK.forbidden_words)
    for word in edition.KILNMARK.forbidden_words:
        assert forbidden.search(f"It runs the {word.upper()} first."), word
    assert forbidden.search("the job\n  entries of a run")
    for innocent in ("a shopping list", "whopping", "the spoonful", "order_transformation", "cartel"):
        assert not forbidden.search(innocent), innocent
    assert AMERICAN.search("normalize the names") and AMERICAN.search("its behavior")
    assert not AMERICAN.search("normalise the size of each colour; Bloom level Analyze")


def test_kilnmarks_prompts_are_in_its_own_terms(kilnmark):
    assert "a Kilnmark subject matter expert" in gp.REWRITE_SYSTEM_PROMPT
    assert "Use established knowledge of Kilnmark" in gp.GENERATION_SYSTEM_PROMPT
    assert "Arrows are for Kilnmark nodes only." in gp.EXPLANATION_RULES
    assert "British spelling (normalise, behaviour, colour, catalogue)" in gp.WRITING_RULES
    assert "a quality gate stays a quality gate" in gp.PROOFREAD_RULES
    # The rules' own words, in British English.
    assert "capitalisation" in gp.PROOFREAD_RULES and "summarise" in gp.PROOFREAD_RULES
    assert "capitalisation" in gp.REWRITE_CHECK_RULES
    assert "ending in a\n  full stop," in gp.ANSWER_RULES and "period" not in gp.ANSWER_RULES
    assert "neighbouring feature" in gp.GENERATION_SYSTEM_PROMPT
    # Every slot was filled.
    for name in gp.PROMPT_NAMES:
        assert "<<" not in getattr(gp, name), name


def test_kilnmarks_worked_example_is_a_whole_question_in_the_house_form(kilnmark):
    example = edition.KILNMARK.prompt_example
    assert example in gp.GENERATION_SYSTEM_PROMPT
    for part in ("Scenario:", "Stem:", "Keys:", "Distractors:", "Explanation:"):
        assert f"  {part} " in example
    # The stem is only a question and names its number; the explanation has
    # a key term in bold and two paragraphs.
    stem = re.search(r'Stem: "([^"]+)"', example).group(1)
    assert stem.startswith("Which two ") and stem.endswith("?")
    assert "**splits the rows**" in example and "\\n\\n" in example
    # Code in every answer or in none (ANSWER_RULES).
    answers = re.findall(r'"(It [^"]+)"', example)
    assert len(answers) == 4 and all("`" in a for a in answers)


def test_each_edition_has_every_prompt_part():
    parts = [name for name in edition.Edition.__dataclass_fields__ if name.startswith("prompt_")]
    assert len(parts) >= 9
    for ed in edition.EDITIONS.values():
        for name in parts:
            assert getattr(ed, name).strip(), f"{ed.id}.{name}"
        assert ed.product_short and ed.component and ed.names_module
        assert len(ed.level_names) == 3
    assert not whole_word(edition.KILNMARK.forbidden_words).search(
        " ".join(getattr(edition.KILNMARK, name) for name in parts))


# ── The gate ────────────────────────────────────────────────────────

def test_the_default_edition_has_no_forbidden_words_so_its_gate_is_unchanged(default_edition):
    q = _q(stem="What does a transformation do?", explanation="A **hop** carries rows in PDI.")

    assert default_edition.forbidden_words == ()
    assert question_gate.forbidden_word_notes(q) == []
    assert not [m for _f, m in question_gate.house_findings(q) if "another product" in m]


def test_kilnmark_holds_a_question_that_uses_another_products_terms(kilnmark):
    q = _q(stem="What does a Transformation do with a row that fails?", status="draft")

    found = question_gate.house_findings(q)

    assert ("stem", 'Names another product or uses its terms: "Transformation". '
                    "Kilnmark has nodes, edges, pipelines and flows.") in found
    assert question_gate.pass_gate(q, found) == "review"
    assert "Transformation" in q.review_history[-1]["comment"]


def test_the_check_names_every_word_and_the_part_it_is_in(kilnmark):
    q = _q(scenario="A team opens Spoon and runs a job  entry.",
           key="The hops carry it.", explanation="PDI reads the .ktr file.")

    notes = dict(question_gate.forbidden_word_notes(q))

    assert set(notes) == {"scenario", "options", "explanation"}
    assert '"Spoon", "job entry"' in notes["scenario"]
    assert '"hops"' in notes["options"]
    assert '"PDI", "ktr"' in notes["explanation"]


def test_only_whole_words_are_found(kilnmark):
    q = _q(scenario="A shop sends orders. The team goes shopping for a cartel of whopping files.",
           stem="What does `order_transformation` hold after a row fails?")

    assert question_gate.forbidden_word_notes(q) == []


def test_a_clean_kilnmark_question_passes_the_check(kilnmark):
    assert question_gate.forbidden_word_notes(_q()) == []


# ── Citations ───────────────────────────────────────────────────────

def test_the_default_edition_joins_a_citation_with_an_em_dash(default_edition):
    assert words.join_citation("One Pipeline, Many Files", "Section") == "One Pipeline, Many Files \u2014 Section"
    assert words.join_citation("Lab", "") == "Lab" and words.join_citation("", "Section") == "Section"
    assert words.split_citation("Lab 1 \u2014 Your First Win") == ["Lab 1", "Your First Win"]
    assert words.dashed("Done \u2014 3 produced") == "Done \u2014 3 produced"


def test_kilnmark_joins_a_citation_with_a_bar_and_never_an_em_dash(kilnmark):
    made = words.join_citation("Gates, rules and scores", "What happens - when rows fail")

    assert made == "Gates, rules and scores | What happens - when rows fail"
    assert words.split_citation(made) == ["Gates, rules and scores", "What happens - when rows fail"]
    assert words.dashed("Done \u2014 3 produced") == "Done - 3 produced"


def test_kilnmark_still_reads_a_citation_joined_before_it_had_a_separator(kilnmark):
    # Written, never: read, so a question filed with the older em dash
    # still finds its lab.
    older = "Quality gates \u2014 What happens when rows fail"

    assert words.split_citation(older) == ["Quality gates", "What happens when rows fail"]
    assert words.citation_starts_with(older, "Quality gates")
    assert course_filing.CourseMap(lab_of_title={"Quality gates": "03-gates"}).lab_for(older) == "03-gates"
    assert "\u2014" not in words.join_citation(*words.split_citation(older))


@pytest.mark.parametrize("name", ["pentaho", "kilnmark"])
def test_what_joins_a_citation_is_what_takes_it_apart(name, as_edition):  # noqa: F811
    as_edition(name)
    cmap = course_filing.CourseMap(lab_of_title={"Quality gates": "03-gates", "Quality": "02-quality"})
    topic = words.join_citation("Quality gates", "What happens when rows fail")

    assert cmap.lab_for(topic) == "03-gates"
    assert cmap.lab_for("Quality gates") == "03-gates"
    assert cmap.lab_for("Quality gates and more") == ""

    # A course's citation: its title, then the module and the page. Each
    # part is tried as a lab's title, the last first, with and without a
    # trailing bracket.
    cited = words.citation_in_course("A Course", words.join_citation("Module", "Page (Extra)"))
    assert words.citation_without_course(cited) == words.join_citation("Module", "Page (Extra)")
    assert grounding_mod._citation_parts(cited) == ["Page (Extra)", "Page", "Module"]


def test_the_exporter_builds_a_course_citation_with_the_shared_function(default_edition):
    q = Question(id="a-m1-q1", stem="Which one?", key="a", distractors=["b"], topic="Loading")

    assert pcm_exam_items([q], source_label="A Course")[0]["source"] == "A Course: Loading"
    assert words.citation_in_course("A Course", "Loading") == "A Course: Loading"


def _one_lab_course(root: Path, **course) -> None:
    lab = root / "a-course" / "01-gates"
    lab.mkdir(parents=True)
    prose = "A quality gate checks every row that passes through it against its rules. " * 6
    (lab / "guide.md").write_text(f"## What happens when rows fail\n\n{prose}\n", encoding="utf-8")
    (lab / "manifest.json").write_text(json.dumps({"title": "Quality gates"}), encoding="utf-8")
    (root / "a-course" / "course.json").write_text(json.dumps({"title": "A Course", **course}),
                                                   encoding="utf-8")


def test_the_default_editions_section_titles_are_built_as_before(default_edition, tmp_path):
    _one_lab_course(tmp_path)

    titles = [s.title for s in load_pcm_course(tmp_path, "a-course")]

    assert titles == ["Quality gates \u2014 What happens when rows fail"]
    assert course_filing.CourseMap(lab_of_title={"Quality gates": "01-gates"}).lab_for(titles[0]) == "01-gates"


def test_kilnmarks_section_titles_are_built_with_its_separator(kilnmark, tmp_path):
    _one_lab_course(tmp_path, edition="kilnmark")

    titles = [s.title for s in load_pcm_course(tmp_path, "a-course")]

    assert titles == ["Quality gates | What happens when rows fail"]


# ── The product's names ─────────────────────────────────────────────

def test_the_default_edition_still_puts_its_products_capitals_back(default_edition):
    assert writing_style.tidy("Use a Stream Lookup, then 'Filter Rows'.") == "Use a Stream lookup, then Filter rows."
    assert writing_style.flow_notes("Why.\n\nTable input \u2192 Filter rows \u2192 Table output") == []
    assert writing_style.tidy("The Quality Gate stops it.") == "The Quality Gate stops it."


def test_kilnmark_applies_none_of_the_default_products_names(kilnmark):
    # "Stream Lookup" is another product's step: Kilnmark has no such name,
    # so its capitals are nobody's to put back.
    assert writing_style.tidy("Use a Stream Lookup here.") == "Use a Stream Lookup here."
    assert writing_style.tidy("Then a Table Output writes it.") == "Then a Table Output writes it."
    notes = writing_style.flow_notes("Why.\n\nTable input \u2192 Table output")
    assert notes == ['The flow line names "Table input", "Table output", which Kilnmark has no node '
                     "called. Use Kilnmark's node names, or drop the line."]


def test_kilnmark_puts_its_own_capitals_back_and_knows_its_own_nodes(kilnmark):
    assert writing_style.tidy("The Quality Gate sets them aside.") == "The Quality gate sets them aside."
    assert writing_style.tidy("Add 'Remove Duplicates' and an As-Of Join.") == \
        "Add Remove duplicates and an As-of join."
    assert writing_style.tidy("a quality gate, in lower case, is the idea") == \
        "a quality gate, in lower case, is the idea"
    assert writing_style.flow_notes(
        "Why.\n\nRead a table or file \u2192 the Quality gate node \u2192 Write to a table or file") == []
    assert writing_style.flow_notes("Why.\n\nread \u2192 gate \u2192 write") == []
    assert writing_style.flow_notes("Why.\n\nrun-pipeline \u2192 notify") == []


@pytest.mark.parametrize("name", ["pentaho", "kilnmark"])
def test_no_edition_changes_a_words_spelling(name, as_edition):  # noqa: F811
    as_edition(name)
    for text in ("The colour of the catalogue is normalised.", "The color of the catalog is normalized.",
                 "Its behaviour is summarised in the centre."):
        assert writing_style.tidy(text) == text


def test_kilnmarks_node_names_are_the_ones_its_guide_gives():
    from exam_bank.core import kilnmark_names, pdi_names

    assert len(kilnmark_names.NODES) == len(kilnmark_names.NODE_TYPES) == 29
    assert len(set(kilnmark_names.NODES)) == 29
    for name in ("Read a table or file", "Write to a table or file", "Quality gate", "Remove duplicates",
                 "As-of join", "Summarise text"):
        assert name in kilnmark_names.NODES
    assert "run-pipeline" in kilnmark_names.FLOW_LINE_NAMES and "gate" in kilnmark_names.FLOW_LINE_NAMES
    assert not whole_word(edition.KILNMARK.forbidden_words).search(" ".join(kilnmark_names.NAMES))
    # The default edition's list is the two it always was.
    assert pdi_names.NAMES == pdi_names.STEPS + pdi_names.JOB_ENTRIES


# ── Levels and ids ──────────────────────────────────────────────────

def test_the_levels_are_spelled_as_each_edition_spells_them(as_edition):  # noqa: F811
    as_edition("pentaho")
    assert [report.bars()[n]["name"] for n in (1, 2, 3)] == ["Practitioner", "Specialty", "Certified"]
    assert report.BARS[2] == {"name": "Specialty", "applyPlus": 60, "analyzePlus": 30,
                              "evaluate": 5, "recall": 20}
    as_edition("kilnmark")
    assert [report.bars()[n]["name"] for n in (1, 2, 3)] == ["Practitioner", "Speciality", "Certified"]
    assert words.level_name(2) == "Speciality" and words.level_name(9, "?") == "?"


def test_kilnmarks_report_names_the_level_its_own_way(kilnmark, tmp_path):
    course = tmp_path / "gates-speciality"
    course.mkdir()
    (course / "course.json").write_text(json.dumps(
        {"title": "Gates", "edition": "kilnmark", "level": {"number": 2, "name": "Speciality"}}), encoding="utf-8")
    (course / "exam.json").write_text(json.dumps({"questions": [], "passMark": 80}), encoding="utf-8")
    db = ExamBankDB(tmp_path / "bank.db")
    try:
        cert = Certification(name="Gates", source_type="pcm", source_ref="gates-speciality")
        db.save_certification(cert)
        db.save(Question(id="g-m1-q1", stem="Which one?", key="a", distractors=["b", "c", "d"],
                         bloom_level="Remember", certification_id=cert.id))
        made = report.build_report(db, courses_dir=tmp_path)
    finally:
        db.close()

    titles = [f["title"] for exam in made["exams"] for f in exam["findings"]]
    assert any("Level 2 Speciality bar" in t for t in titles), titles
    assert not any("Specialty" in t for t in titles)


def test_a_new_courses_token_skips_each_editions_own_shared_words(as_edition):  # noqa: F811
    as_edition("pentaho")
    assert course_filing._new_token("developer-di-practitioner", set()) == "di"
    assert course_filing._new_token("architect-con-specialty", set()) == "con"
    assert course_filing._new_token("pdi-2hr-lab", set()) == "2hr"
    as_edition("kilnmark")
    assert course_filing._new_token("kilnmark-gates-speciality", set()) == "gates"
    assert course_filing._new_token("pipelines-practitioner", set()) == "pipelines"


# ── The product's documentation ─────────────────────────────────────

def test_the_default_editions_docs_messages_are_as_before(default_edition, monkeypatch):
    assert words.docs_off_reason(True, default_edition.docs_url) == ""
    assert words.docs_off_reason(False, default_edition.docs_url) == \
        "The Pentaho docs connection is off in Settings."
    # An address cleared by hand is not "no server": the edition has one.
    assert words.docs_off_reason(True, "") == ""


def test_kilnmark_has_no_docs_server_and_says_so(kilnmark):
    assert words.docs_off_reason(False, "") == "Kilnmark has no documentation server to search yet."
    assert words.docs_off_reason(True, "") == "Kilnmark has no documentation server to search yet."
    # One typed into Settings is used, and can be switched off like any other.
    assert words.docs_off_reason(True, "https://docs.example.com/mcp") == ""
    assert words.docs_off_reason(False, "https://docs.example.com/mcp") == \
        "The Kilnmark docs connection is off in Settings."


@pytest.fixture
def never_searched(monkeypatch):
    """Fails the test if anything reaches for a documentation server."""
    def refuse(*_a, **_kw):
        raise AssertionError("a documentation server was called")
    monkeypatch.setattr(mcp_client, "search", refuse)
    monkeypatch.setattr(mcp_client, "probe", refuse)


@pytest.fixture
def client():
    from exam_bank.api.app import app
    return TestClient(app)


def test_kilnmarks_chat_answers_from_the_app_docs_and_never_searches(kilnmark, never_searched,
                                                                     client, tmp_path, monkeypatch):
    from exam_bank.api.routers import chat as chat_router
    from exam_bank.core import docs as docs_core

    guides = tmp_path / "docs" / "guides"
    guides.mkdir(parents=True)
    (guides / "09-publishing.md").write_text(
        "# Publishing to a Course\n\n## Publish and push\n\nChoose Publish to write the exam, "
        "then push it so learners get it.\n", encoding="utf-8")
    monkeypatch.setattr(docs_core, "PROJECT_ROOT", tmp_path)
    asked = {}

    def fake_chat(messages, **kwargs):
        asked.update(kwargs, messages=messages)
        return "Choose Publish [A1]."

    monkeypatch.setattr(chat_router, "chat", fake_chat)

    body = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "How do I publish and push an exam?"}]}).json()

    assert body["answered"] is True
    assert body["grounding"]["pentaho"] == {
        "searched": False, "found": 0, "host": "",
        "reason": "Kilnmark has no documentation server to search yet."}
    assert "one kind of question" in asked["system"] and "[P1]" not in asked["system"]
    assert not whole_word(edition.KILNMARK.forbidden_words).search(
        asked["system"] + asked["messages"][-1]["content"])

    nothing = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "zzqq xxyy?"}]}).json()
    assert nothing["answered"] is False
    assert nothing["answer"] == (
        "Nothing in this app's documentation covers that. Kilnmark has no documentation server "
        "to search yet. Try different words: nothing is guessed from outside the documentation.")


def test_kilnmarks_chat_prompt_names_a_docs_site_only_when_one_is_searched(kilnmark):
    assert "docs.example.com" not in chat_core.system_prompt()
    told = chat_core.system_prompt("docs.example.com")
    assert "Kilnmark product documentation from docs.example.com is numbered [P1], [P2]" in told
    assert "how Kilnmark works" in told


def test_kilnmarks_docs_check_and_status_say_there_is_no_server(kilnmark, never_searched, client):
    refused = client.post("/api/import/check-docs", json={"questions": [{"stem": "Which one?", "key": "a"}]})
    assert refused.status_code == 409
    assert refused.json()["detail"] == "Kilnmark has no documentation server to search yet."

    status = client.get("/api/docs-mcp/status").json()
    assert status["ok"] is False and status["url"] == ""
    assert status["error"] == "Kilnmark has no documentation server to search yet."

    checked = docs_check.check(_q())
    assert checked["status"] == "error"
    assert checked["detail"] == "Kilnmark has no documentation server to search yet."


def test_kilnmarks_settings_name_its_own_docs_server(kilnmark, client):
    response = client.put("/api/settings", json={"settings": {"docs_mcp_url": "docs.example.com"}})

    assert response.status_code == 400
    assert "The Kilnmark docs MCP server must be an http:// or https:// address" in response.json()["detail"]


def test_the_house_style_page_shows_the_running_editions_rules(as_edition, client):  # noqa: F811
    as_edition("kilnmark")
    kilnmark_rules = json.dumps(client.get("/api/house-style").json())
    as_edition("pentaho")
    default_rules = json.dumps(client.get("/api/house-style").json())

    assert "British spelling" in kilnmark_rules and "Kilnmark" in kilnmark_rules
    assert not whole_word(edition.KILNMARK.forbidden_words).search(kilnmark_rules)
    assert "American spelling" in default_rules and "PDI" in default_rules


# ── 3. The ratchet ──────────────────────────────────────────────────

# Lines of exam_bank/**/*.py that still hold the default product's name,
# outside the two files whose job it is to hold it. Every one left is a
# comment or a docstring that tells some history. This number only goes
# down: write the name into a new line and the test fails. When you take a
# line out, lower the ceiling to match.
PRODUCT_NAME_CEILING = 9
NAMED_ON_PURPOSE = {"exam_bank/edition.py", "exam_bank/core/pdi_names.py"}


def _lines_naming_the_default_product() -> list[str]:
    name = edition.PENTAHO.product
    found = []
    for path in sorted((ROOT / "exam_bank").rglob("*.py")):
        where = path.relative_to(ROOT).as_posix()
        if where in NAMED_ON_PURPOSE:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if name in line:
                found.append(f"{where}:{number}: {line.strip()}")
    return found


def test_the_default_products_name_is_written_in_no_new_line():
    found = _lines_naming_the_default_product()

    assert len(found) <= PRODUCT_NAME_CEILING, (
        f"{len(found)} lines name {edition.PENTAHO.product}, more than {PRODUCT_NAME_CEILING}. "
        "Read the name from edition.current() instead:\n" + "\n".join(found))


def test_no_prompt_or_check_names_the_default_product_in_its_code():
    # The files this change made the edition's: none may name a product.
    cleaned = ("core/generation_prompts.py", "core/question_refinement.py", "core/question_generation.py",
               "core/chat.py", "core/writing_style.py", "core/question_gate.py", "core/docs_check.py",
               "core/grounding.py", "core/course_filing.py", "core/report.py", "core/words.py",
               "core/kilnmark_names.py", "api/routers/chat.py", "api/routers/importing.py",
               "api/routers/settings.py", "api/routers/questions.py")
    found = [line for line in _lines_naming_the_default_product()
             if line.split(":", 1)[0].removeprefix("exam_bank/") in cleaned]
    assert found == []
