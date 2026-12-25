"""The edition switch: one code base, one bank for each product's courses.

Run the whole suite as the default edition and again with
``VITE_PCM_EDITION=kilnmark``. These tests fix what an edition decides,
whichever edition the run is, by loading the module afresh.
"""

from __future__ import annotations

import importlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from exam_bank import edition

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def as_edition(monkeypatch):
    """Switch `edition.current()` for one test, and put it back after."""
    def _set(name: str):
        monkeypatch.setenv(edition.ENV_VAR, name)
        edition._reset_for_tests()
        return edition.current()
    yield _set
    monkeypatch.undo()
    edition._reset_for_tests()


def _fresh_config(env: dict[str, str], tmp_path: Path) -> dict:
    """Import utils.config in a new interpreter and report what it chose.

    A new process because the module decides its paths at import, and
    because that is what happens on a real start.
    """
    code = (
        "import json, sys\n"
        "from exam_bank.utils import config as c\n"
        "from exam_bank import edition as e\n"
        "print(json.dumps({'edition': e.current().id, 'assets': str(c.ASSETS_DIR),\n"
        " 'db': str(c.DB_PATH), 'db_exists': c.DB_PATH.exists(),\n"
        " 'courses': c.config.pcm_courses_dir, 'docs_on': c.config.docs_mcp_enabled,\n"
        " 'docs_url': c.config.docs_mcp_url, 'repo': c.config.courses_repo_url}))\n"
    )
    full = {k: v for k, v in os.environ.items()
            if k not in ("PEB_STATE_DIR", "PCM_REPO", "PCM_COURSES_DIR", edition.ENV_VAR,
                         "PEB_EDITOR_COURSES_DIR", "PEB_EDITOR_SEED_DIR", "PEB_SEED_DIR")}
    full.update(env)
    full["PYTHONDONTWRITEBYTECODE"] = "1"
    # A home folder of the test's own, so a real ~/.question_bank on the
    # machine that runs the tests cannot decide the answer.
    full["USERPROFILE"] = str(tmp_path / "home")
    full["HOME"] = str(tmp_path / "home")
    full.setdefault("APPDATA", str(tmp_path / "appdata"))
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=full,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


# ── Choosing the edition ────────────────────────────────────────────

def test_the_default_edition_is_the_one_this_code_first_shipped_as():
    assert edition.DEFAULT_ID == "pentaho"
    assert edition.resolve("") is edition.PENTAHO
    assert edition.resolve(None) is edition.PENTAHO


def test_a_name_that_is_no_edition_is_an_error_not_a_fall_back():
    with pytest.raises(edition.UnknownEdition):
        edition.resolve("Kilnmark")        # exact and lower case
    with pytest.raises(edition.UnknownEdition):
        edition.resolve("nonesuch")


def test_the_variable_wins_over_the_marker_file(as_edition):
    assert as_edition("kilnmark") is edition.KILNMARK
    assert as_edition("pentaho") is edition.PENTAHO


# ── Two editions never share anything that holds work ───────────────

@pytest.mark.parametrize("name", ["app_name", "manager_name", "editor_name", "app_id",
                                  "editor_app_id", "client_name", "results_kind",
                                  "bank_key", "docs_name", "product"])
def test_no_edition_borrows_another_editions_names(name):
    values = [getattr(e, name) for e in edition.EDITIONS.values()]
    assert len(set(values)) == len(values), name


def test_the_install_key_and_identifier_are_what_the_editor_looks_for():
    # The Content Editor's api/edition.py names these; its Questions
    # button finds a bank by them and by nothing else.
    assert edition.KILNMARK.bank_key == r"SOFTWARE\Kilnmark\ExamBank"
    assert edition.KILNMARK.app_id == "com.kilnmark.exam-bank"
    assert edition.PENTAHO.bank_key == r"SOFTWARE\Pentaho\ExamBank"
    assert edition.PENTAHO.app_id == "com.pentaho.exam-bank"


def test_a_checkout_keeps_each_editions_bank_apart(tmp_path):
    default = _fresh_config({}, tmp_path)
    other = _fresh_config({edition.ENV_VAR: "kilnmark"}, tmp_path)
    assert default["edition"] == "pentaho" and other["edition"] == "kilnmark"
    assert default["db"] != other["db"]
    assert Path(other["assets"]).name == "kilnmark"


def test_only_the_default_edition_adopts_a_bank_from_the_old_home_folder(tmp_path):
    home = tmp_path / "home" / ".question_bank"
    home.mkdir(parents=True)
    (home / "question_bank.db").write_bytes(b"another product's questions")
    for name, adopts in (("kilnmark", False), ("pentaho", True)):
        state = tmp_path / f"state-{name}"
        got = _fresh_config({edition.ENV_VAR: name, "PEB_STATE_DIR": str(state)}, tmp_path)
        assert got["db_exists"] is adopts, name


# ── Courses ─────────────────────────────────────────────────────────

def _course(root: Path, slug: str, **extra) -> None:
    folder = root / slug
    folder.mkdir(parents=True)
    (folder / "course.json").write_text(json.dumps({"id": slug, "title": slug, **extra}),
                                        encoding="utf-8")


def test_a_bank_lists_only_its_own_editions_courses(tmp_path, as_edition):
    from exam_bank.core.pcm_reader import list_pcm_courses
    _course(tmp_path, "plain")                       # no key: the default edition's
    _course(tmp_path, "marked", edition="kilnmark")
    as_edition("pentaho")
    assert [c["slug"] for c in list_pcm_courses(tmp_path)] == ["plain"]
    as_edition("kilnmark")
    assert [c["slug"] for c in list_pcm_courses(tmp_path)] == ["marked"]


def test_kilnmark_never_reads_the_managers_own_courses_folder(tmp_path):
    manager = tmp_path / "manager"
    _course(manager / "courses", "someone-elses")
    got = _fresh_config({edition.ENV_VAR: "kilnmark", "PCM_REPO": str(manager),
                         "PEB_STATE_DIR": str(tmp_path / "s1")}, tmp_path)
    assert got["courses"] == ""
    # The default edition does read it, as it always has.
    got = _fresh_config({"PCM_REPO": str(manager),
                         "PEB_STATE_DIR": str(tmp_path / "s2")}, tmp_path)
    assert Path(got["courses"]) == manager / "courses"


def test_a_named_courses_folder_is_used_by_either_edition(tmp_path):
    named = tmp_path / "named"
    _course(named, "a-course", edition="kilnmark")
    for name in ("kilnmark", "pentaho"):
        got = _fresh_config({edition.ENV_VAR: name, "PCM_COURSES_DIR": str(named),
                             "PEB_STATE_DIR": str(tmp_path / f"s-{name}")}, tmp_path)
        assert Path(got["courses"]) == named, name


def test_kilnmark_finds_its_editors_own_courses_folder(tmp_path):
    appdata = tmp_path / "appdata"
    _course(appdata / "com.kilnmark.content-editor" / "courses", "one", edition="kilnmark")
    got = _fresh_config({edition.ENV_VAR: "kilnmark", "APPDATA": str(appdata),
                         "PEB_STATE_DIR": str(tmp_path / "s")}, tmp_path)
    if os.name == "nt":
        assert Path(got["courses"]) == appdata / "com.kilnmark.content-editor" / "courses"


def test_the_editors_handover_names_the_courses_folder(tmp_path, as_edition, monkeypatch):
    from exam_bank.api import launch
    as_edition("kilnmark")
    monkeypatch.setenv("PCM_REPO", str(tmp_path / "manager"))
    monkeypatch.delenv("PCM_COURSES_DIR", raising=False)
    assert launch._handed_over_courses_dir() is None      # never <manager>/courses
    monkeypatch.setenv("PCM_COURSES_DIR", str(tmp_path / "mine"))
    assert launch._handed_over_courses_dir() == tmp_path / "mine"
    as_edition("pentaho")
    monkeypatch.delenv("PCM_COURSES_DIR", raising=False)
    assert launch._handed_over_courses_dir() == tmp_path / "manager" / "courses"


# ── Publish and the docs connection ─────────────────────────────────

def test_kilnmark_starts_with_no_repository_and_no_docs_server(tmp_path):
    got = _fresh_config({edition.ENV_VAR: "kilnmark",
                         "PEB_STATE_DIR": str(tmp_path / "s")}, tmp_path)
    assert got["repo"] == "" and got["docs_url"] == "" and got["docs_on"] is False


def test_a_push_with_no_repository_is_refused_in_words(tmp_path, as_edition):
    from exam_bank.core import distribution
    as_edition("kilnmark")
    with pytest.raises(distribution.DistributionRefused) as err:
        distribution.preflight(tmp_path, "any", repo_url="", repo_ref="main")
    assert "no course repository" in str(err.value)
    assert "Pentaho" not in str(err.value)


# ── The guide ───────────────────────────────────────────────────────

def _guide(root: Path) -> None:
    (root / "docs" / "guides").mkdir(parents=True)
    (root / "docs" / "ai").mkdir(parents=True)
    (root / "README.md").write_text("# Default\n\ndefault readme\n", encoding="utf-8")
    (root / "docs" / "guides" / "01-start.md").write_text("# Start\n\ndefault start\n", encoding="utf-8")
    (root / "docs" / "ai" / "02-docs-connection.md").write_text("# Docs\n\ndefault docs\n", encoding="utf-8")
    own = root / "docs" / "editions" / "kilnmark"
    (own / "docs" / "guides").mkdir(parents=True)
    (own / "README.md").write_text("# Own\n\nown readme\n", encoding="utf-8")
    (own / "docs" / "guides" / "05-only-here.md").write_text("# Only here\n\nown page\n", encoding="utf-8")
    (own / "omit.txt").write_text("# left out\ndocs/ai/02-docs-connection.md\n", encoding="utf-8")


def test_an_edition_reads_its_own_pages_and_leaves_out_the_omitted(tmp_path, as_edition):
    from exam_bank.core import docs
    _guide(tmp_path)
    as_edition("kilnmark")
    pages = {p.path: p.text.strip() for p in docs.list_pages(tmp_path)}
    assert pages == {
        "README.md": "own readme",
        "docs/guides/01-start.md": "default start",      # no copy of its own: shared
        "docs/guides/05-only-here.md": "own page",
    }


def test_the_default_edition_never_reads_an_editions_folder(tmp_path, as_edition):
    from exam_bank.core import docs
    _guide(tmp_path)
    as_edition("pentaho")
    pages = {p.path: p.text.strip() for p in docs.list_pages(tmp_path)}
    assert pages == {
        "README.md": "default readme",
        "docs/guides/01-start.md": "default start",
        "docs/ai/02-docs-connection.md": "default docs",
    }


def _word_pattern(words):
    return re.compile(
        r"(?<![A-Za-z0-9])(" + "|".join(re.escape(w) for w in words) + r")(?![A-Za-z0-9])",
        re.IGNORECASE,
    )


def test_no_page_of_the_kilnmark_guide_uses_a_word_it_forbids(as_edition):
    """The guide the Documentation screen shows and AI Chat answers from."""
    from exam_bank.core import docs
    ed = as_edition("kilnmark")
    pattern = _word_pattern(ed.forbidden_words)
    hits = []
    pages = docs.list_pages(ROOT)
    assert len(pages) >= 10, "the Kilnmark guide has lost its pages"
    for page in pages:
        for number, line in enumerate((page.title + "\n" + page.text).splitlines(), 1):
            for found in pattern.findall(line):
                hits.append(f"{page.path}:{number}: {found}")
            if "\u2014" in line:
                hits.append(f"{page.path}:{number}: an em dash")
    assert not hits, "\n".join(hits[:40])


# ── The installer's files agree with the descriptor ─────────────────

def test_the_kilnmark_installer_is_built_from_the_editions_own_names():
    overlay = json.loads((ROOT / "desktop/src-tauri/tauri.kilnmark.conf.json").read_text(encoding="utf-8"))
    km = edition.KILNMARK
    assert overlay["productName"] == km.app_name
    assert overlay["identifier"] == km.app_id
    assert overlay["app"]["windows"][0]["title"] == km.app_name
    # The Content Editor looks for exactly this program in the folder the
    # key names (its api/edition.py, exam_bank_exes).
    assert overlay["mainBinaryName"] == "kilnmark-exam-bank"
    assert overlay["bundle"]["windows"]["nsis"]["installMode"] == "both"
    hooks = (ROOT / "desktop/src-tauri/nsis/kilnmark-hooks.nsh").read_text(encoding="utf-8")
    assert f'!define PEB_EDITION_REGKEY "{km.bank_key}"' in hooks
    assert f'!define PEB_EDITION_ID "{km.app_id}"' in hooks
    assert "!define PEB_EDITION_HIVE SHCTX" in hooks
    text = json.dumps(overlay) + hooks
    assert not _word_pattern(km.forbidden_words).findall(text)
    for icon in overlay["bundle"]["icon"]:
        assert (ROOT / "desktop/src-tauri" / icon).is_file(), icon


def test_the_default_installer_registers_where_it_always_has():
    hooks = (ROOT / "desktop/src-tauri/nsis/hooks.nsh").read_text(encoding="utf-8")
    pe = edition.PENTAHO
    assert f'!define PEB_EDITION_REGKEY "{pe.bank_key}"' in hooks
    assert "!define PEB_EDITION_HIVE HKLM" in hooks
    base = json.loads((ROOT / "desktop/src-tauri/tauri.conf.json").read_text(encoding="utf-8"))
    assert base["productName"] == pe.app_name and base["identifier"] == pe.app_id
    assert base["bundle"]["windows"]["nsis"]["installerHooks"] == "nsis/hooks.nsh"


def test_staging_knows_every_edition_by_its_own_name():
    stage = (ROOT / "desktop/scripts/stage-app.ps1").read_text(encoding="utf-8")
    for ed in edition.EDITIONS.values():
        assert f'{ed.id} = "{ed.app_name}"' in stage, ed.id
