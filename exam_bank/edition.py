"""Which edition this Exam Bank is, and everything that follows from it.

The Content Manager and the Content Editor build as editions (their
docs/EDITIONS.md): one code base, one build for each product's courses.
The Exam Bank follows the same switch. This module is the back end's
half: the names it shows and registers under, the folder its bank lives
in, the editor and the courses it looks for, where Publish sends an exam,
the documentation it searches, and the words its prompts and its gate use.
The pages' half is ``frontend/src/editions.ts``.

How the edition is chosen, first answer wins:

1. ``VITE_PCM_EDITION`` in the environment. The same variable the pages,
   the Content Editor and the Content Manager are built with, so one
   setting decides all of them. ``scripts/with-edition.mjs`` sets it.
2. ``exam_bank/edition.txt``, one word. The installer build writes it into
   the staged copy (``desktop/scripts/stage-app.ps1``), because an
   installed bank has no shell to set a variable in.
3. The default edition.

A name that is no edition is an error, never a quiet fall back: a bank
that guessed the wrong edition would open, and could publish into,
another product's courses.

**Never write a product's name into a route, a prompt or a check.** Add a
field here and read it from ``edition.current()``. ``tests/test_edition.py``
counts the lines that still break this and fails when the count goes up.

Two banks never share a database. The installed shell keeps each
edition's bank under its own identifier (``app_id``), and a checkout run
as a second edition keeps its state in ``assets/<edition id>`` (see
``utils/config.state_dir``).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
MARKER_FILE = PACKAGE_DIR / "edition.txt"
ENV_VAR = "VITE_PCM_EDITION"
DEFAULT_ID = "pentaho"

# The key in course.json that says which edition a course belongs to. The
# default edition's courses carry no key; every other edition's carry its
# id. The manager's scaffolder writes it and its checker reads it.
COURSE_KEY = "edition"


@dataclass(frozen=True)
class Edition:
    id: str

    # ── Identity ──
    app_name: str                 # the window, the API's title, the chat
    manager_name: str             # the learner's app, in messages
    editor_name: str              # the authoring app, in messages
    app_id: str                   # the installed shell's identifier: its state folder
    editor_app_id: str            # the editor's, for its seeded courses
    client_name: str              # how this app names itself to a docs server
    results_kind: str             # the marker inside a results export

    # ── Finding the other tools and the courses ──
    bank_key: str                 # registry: where an install records itself
    hint_keys: tuple[str, ...]    # registry: where a courses hint may be
    manager_checkout: str         # a sibling folder a checkout looks for; "" for none
    # Do this edition's courses live in the manager's own courses folder?
    # Only the edition the manager's repository holds courses for. Any
    # other is told where its courses are, and never reads that folder.
    courses_in_manager: bool
    git_install_dirs: tuple[str, ...]   # install folders that carry a git

    # ── The bank ──
    # Only the edition this code first shipped as may adopt a bank from
    # the old home-folder location. Any other edition starts empty: it
    # must never begin life holding another product's questions.
    adopts_legacy_bank: bool

    # ── Publish ──
    # "" means this edition has no course repository yet. Publish still
    # writes the course's own exam file, and says there is nowhere to push.
    courses_repo_url: str
    courses_repo_ref: str
    courses_repo_name: str        # the repository, in a sentence

    # ── Product documentation (AI Chat, Import's docs check) ──
    docs_url: str                 # the MCP address; "" when the product has none
    docs_host: str                # the site, as named on screen
    docs_name: str                # "<product> documentation", as a heading

    # ── Words ──
    product: str                  # the product the courses teach
    english: str                  # "American" or "British"
    # Words a question of this edition never uses. The Content Manager's
    # and the Content Editor's editions hold the same list.
    forbidden_words: tuple[str, ...] = field(default_factory=tuple)
    # Said after the word found, when the gate holds a question for using
    # one of them: what this product has instead. "" with no such words.
    own_terms: str = ""

    # ── Levels, citations and dashes (core/words.py) ──
    # The three rungs of the course ladder, as a person reads them.
    level_names: tuple[str, ...] = ("Practitioner", "Specialty", "Certified")
    # Between the parts of a citation: "lab<separator>section".
    citation_separator: str = " \u2014 "
    # Between two parts of a sentence or a line, where the default edition
    # writes an em dash.
    dash: str = " \u2014 "
    # Words of a course's folder name a question id is never named for: a
    # role, a level or a product that several courses share.
    course_token_skip: tuple[str, ...] = ()

    # ── The product's own names (core/writing_style.py) ──
    product_short: str = ""       # how a prompt or a note names the product
    component: str = ""           # what a pipeline is built from: "step", "node"
    # The module in exam_bank/core that lists the product's component names
    # (NAMES, and FLOW_LINE_NAMES for what else a flow line may hold). The
    # writing standard puts a Title Case slip back to the product's own
    # spelling and checks a flow line against them. "" for no list.
    names_module: str = ""

    # ── Prompts (core/generation_prompts.py, core/chat.py) ──
    # Each is the part of a prompt that is about the product, word for word
    # as the model reads it; the rules around them are shared. The default
    # edition's are pinned by tests/fixtures/default_edition_texts.json.
    prompt_unseen_example: str = ""      # something a candidate cannot see
    prompt_term_example: str = ""        # an author's term a rewrite keeps
    prompt_visuals: str = ""             # EXPLANATION_RULES: the three visuals
    prompt_code_rule: str = ""           # WRITING_RULES: what goes in code
    prompt_names_rule: str = ""          # WRITING_RULES: the product's names
    prompt_spelling_rule: str = ""       # WRITING_RULES: which English
    prompt_list_rule: str = ""           # WRITING_RULES: commas in a list
    prompt_example: str = ""             # GENERATION_SYSTEM_PROMPT: one worked question
    prompt_how_product_works: str = ""   # AI Chat: the second thing it answers


# The default edition's prompt parts, exactly as they stood in
# core/generation_prompts.py before the edition switch. Not to be reworded
# in passing: a model's output follows these to the letter.
_PENTAHO_VISUALS = """\
  - Order: a flow line of PDI's exact step or job entry names joined by
    arrows - Table input → Filter rows → Table output. Never a generic name
    ("Input step") or something that is not a step ("Preview"). Arrows are
    for PDI steps only.
  - Code: a code block of the piece the answer turns on - a JSONPath or
    regular expression, SQL, MDX, XML, a properties or JSON file: a line of
    ``` with the language (json, sql, xml, properties, regex), the code, and
    a line of ```. Inside the JSON string that is
    "\\n\\n```json\\n{...}\\n```\\n\\n". Only code the question gives, or a
    minimal sample of the structure it describes, valid as written (JSON
    that parses).
  - Structure: a small diagram in a code block marked text - a hierarchy's
    levels, a report's bands, nested grants, a folder tree - drawn with
    indentation, one item per line."""

_PENTAHO_CODE_RULE = """\
- `code` (backticks) only for an exact name or literal as it appears in a
  file, field, query or screen: field, column, table and key names, file
  names, paths, variables, expressions, and literal values as typed -
  `region_code`, `$.customers[*].region_code`, `kettle.properties`,
  `${INPUT_DIR}`, `Y`. Never in quotation marks. NOT for ordinary nouns
  (customer data, order records, a region file) and NOT for numbers in a
  sentence (a price of 49.99, 20 rows)."""

_PENTAHO_NAMES_RULE = """\
- PDI steps, job entries, perspectives and menu items are named exactly as PDI
  shows them, as plain text without quotes: Stream lookup, Filter rows, Text
  file input, Select values. Add "step" or "option" where the name could be
  read as an ordinary word: the Copy option."""

_PENTAHO_SPELLING_RULE = """\
- American spelling (normalize, behavior, color), except in a product's own
  names (Row normaliser)."""

_PENTAHO_LIST_RULE = """\
- A serial comma before "and" or "or" in a list of three or more: fields,
  rows, and steps."""

_PENTAHO_EXAMPLE = """\
  Scenario: "A retailer runs separate customer, order and loyalty systems, and each \
team keeps its own copy of the customer record."
  Stem: "What are two reasons to use Pentaho Data Integration (PDI) to break down \
those data silos?"
  Keys: ["PDI can provide a complete 360-degree view of the master data, such as \
customer or patient records.", "PDI creates a central, searchable data repository for \
the entire data estate."]
  Distractors: ["PDI automatically classifies disparate data for easier search and \
retrieval.", "PDI helps businesses comply with key regulations like HIPAA and EHR."]
  Explanation: "PDI **integrates disparate sources** into one unified view of the \
master data, so every team works from the same customer record instead of its own \
copy.\\n\\nBecause the integrated data lands in one place, it also becomes a \
**central, searchable repository** for the whole data estate.\""""

# Kilnmark's. Every product fact here is from the product's own guides as
# of v0.2.4: the node names from the "Reference: pipeline nodes" guide, and
# the worked question from "Quality gates" ("What happens when rows fail":
# quarantine sends rows failing any rule to `quarantine` and the rest to
# `out`; the run goes on unless a threshold is crossed or a check of the
# whole data fails; with nothing connected to `quarantine` the failing rows
# are dropped; stop fails the run and warn only records). British English,
# and no em dash anywhere.
_KILNMARK_VISUALS = """\
  - Order: a flow line of Kilnmark's exact node names joined by arrows -
    Read a table or file → Filter rows → Write to a table or file. Never a
    generic name ("Input node") or something that is not a node
    ("Preview"). Arrows are for Kilnmark nodes only.
  - Code: a code block of the piece the answer turns on - a pipeline's or
    a flow's YAML, an expression, a regular expression, SQL or JSON: a line
    of ``` with the language (yaml, sql, json, regex), the code, and a line
    of ```. Inside the JSON string that is
    "\\n\\n```yaml\\nmode: replace\\n```\\n\\n". Only code the question
    gives, or a minimal sample of the structure it describes, valid as
    written (JSON that parses).
  - Structure: a small diagram in a code block marked text - a pipeline's
    branches, a source's tables, a folder tree - drawn with indentation,
    one item per line."""

_KILNMARK_CODE_RULE = """\
- `code` (backticks) only for an exact name or literal as it appears in a
  file, column, query or screen: column, table and key names, file names,
  paths, parameters, expressions, and literal values as typed -
  `region_code`, `crm.customers`, `on_fail: quarantine`, `${status}`, `GB`.
  Never in quotation marks. NOT for ordinary nouns (customer data, order
  records, a region file) and NOT for numbers in a sentence (a price of
  49.99, 20 rows)."""

_KILNMARK_NAMES_RULE = """\
- Kilnmark's nodes, pages, tabs and buttons are named exactly as Kilnmark
  shows them, as plain text without quotes: Quality gate, Filter rows,
  Remove duplicates, Select columns. Add "node" or "page" where the name
  could be read as an ordinary word: the Join node."""

_KILNMARK_SPELLING_RULE = """\
- British spelling (normalise, behaviour, colour, catalogue), except in
  code and in a name written exactly as it appears."""

_KILNMARK_LIST_RULE = """\
- No comma before "and" or "or" at the end of a list: columns, rows and
  nodes."""

_KILNMARK_EXAMPLE = """\
  Scenario: "A team loads customer records into a warehouse table every night. The \
pipeline has a quality gate whose `on_fail` setting is `quarantine`, and some rows \
fail its rules."
  Stem: "Which two things does the gate do with the rows?"
  Keys: ["It sends the rows that fail any rule to its `quarantine` output.", "It sends \
the rows that pass every rule to its `out` output."]
  Distractors: ["It sends every row to its `out` output and only records the \
failures.", "It fails the run and sends no row to its `quarantine` output."]
  Explanation: "A quality gate set to quarantine **splits the rows** as they pass. \
Rows that fail any rule go to its `quarantine` output, and the rest go to `out`.\\n\\n\
The run goes on with the rows that passed, unless a threshold on the gate is crossed \
or a check of the whole data fails. A write connected to the `quarantine` output keeps \
the rows set aside. With nothing connected there, those rows are dropped.\""""


PENTAHO = Edition(
    id="pentaho",
    app_name="Pentaho Exam Bank",
    manager_name="Pentaho Content Manager",
    editor_name="Pentaho Content Editor",
    app_id="com.pentaho.exam-bank",
    editor_app_id="com.pentaho.content-editor",
    client_name="pentaho-exam-bank",
    results_kind="pentaho-exam-bank-results",
    bank_key=r"SOFTWARE\Pentaho\ExamBank",
    hint_keys=(
        r"SOFTWARE\Pentaho\ExamBank",
        r"SOFTWARE\Pentaho\ContentEditor",
    ),
    manager_checkout="Pentaho-Content-Manager",
    courses_in_manager=True,
    git_install_dirs=(
        r"C:\Program Files\Pentaho Content Editor",
        r"C:\Program Files\Pentaho Content Manager",
    ),
    adopts_legacy_bank=True,
    courses_repo_url="https://github.com/jporeilly/Pentaho-Courses.git",
    courses_repo_ref="main",
    courses_repo_name="Pentaho-Courses",
    docs_url="https://docs.pentaho.com/~gitbook/mcp",
    docs_host="docs.pentaho.com",
    docs_name="Pentaho documentation",
    product="Pentaho",
    english="American",
    level_names=("Practitioner", "Specialty", "Certified"),
    citation_separator=" \u2014 ",
    dash=" \u2014 ",
    course_token_skip=(
        "developer", "analyst", "architect", "bi",
        "practitioner", "specialty", "certified", "lab", "pdi",
    ),
    product_short="PDI",
    component="step",
    names_module="pdi_names",
    prompt_unseen_example="the optimized transformation",
    prompt_term_example="a driver job stays a driver job",
    prompt_visuals=_PENTAHO_VISUALS,
    prompt_code_rule=_PENTAHO_CODE_RULE,
    prompt_names_rule=_PENTAHO_NAMES_RULE,
    prompt_spelling_rule=_PENTAHO_SPELLING_RULE,
    prompt_list_rule=_PENTAHO_LIST_RULE,
    prompt_example=_PENTAHO_EXAMPLE,
    prompt_how_product_works="how Pentaho's products work",
)

KILNMARK = Edition(
    id="kilnmark",
    app_name="Kilnmark Exam Bank",
    manager_name="Kilnmark Content Manager",
    editor_name="Kilnmark Content Editor",
    app_id="com.kilnmark.exam-bank",
    editor_app_id="com.kilnmark.content-editor",
    client_name="kilnmark-exam-bank",
    results_kind="kilnmark-exam-bank-results",
    bank_key=r"SOFTWARE\Kilnmark\ExamBank",
    hint_keys=(
        r"SOFTWARE\Kilnmark\ExamBank",
        r"SOFTWARE\Kilnmark\ContentEditor",
    ),
    # No sibling: the manager is one code base for every edition, and its
    # own courses folder holds the default edition's courses. A Kilnmark
    # bank is told where its courses are (PCM_COURSES_DIR, the editor's
    # handover, or Settings), never left to find another product's.
    manager_checkout="",
    courses_in_manager=False,
    git_install_dirs=(
        r"C:\Program Files\Kilnmark Content Editor",
        r"C:\Program Files\Kilnmark Content Manager",
    ),
    adopts_legacy_bank=False,
    courses_repo_url="",
    courses_repo_ref="main",
    courses_repo_name="the Kilnmark course repository",
    docs_url="",
    docs_host="",
    docs_name="Kilnmark documentation",
    product="Kilnmark",
    english="British",
    forbidden_words=(
        "Pentaho", "Kettle", "PDI", "Spoon", "Hop", "hops",
        "transformation", "transformations", "job entry", "job entries",
        "Hitachi", "Carte", "kjb", "ktr",
    ),
    own_terms="Kilnmark has nodes, edges, pipelines and flows.",
    level_names=("Practitioner", "Speciality", "Certified"),
    # Never an em dash, and a comma or a hyphen can be inside a lab's title.
    citation_separator=" | ",
    dash=" - ",
    # The levels, in both spellings a folder name may use. No roles: no
    # Kilnmark course has been filed yet, so none is known.
    course_token_skip=(
        "kilnmark", "practitioner", "speciality", "specialty", "certified", "lab",
    ),
    product_short="Kilnmark",
    component="node",
    names_module="kilnmark_names",
    prompt_unseen_example="the optimised pipeline",
    prompt_term_example="a quality gate stays a quality gate",
    prompt_visuals=_KILNMARK_VISUALS,
    prompt_code_rule=_KILNMARK_CODE_RULE,
    prompt_names_rule=_KILNMARK_NAMES_RULE,
    prompt_spelling_rule=_KILNMARK_SPELLING_RULE,
    prompt_list_rule=_KILNMARK_LIST_RULE,
    prompt_example=_KILNMARK_EXAMPLE,
    prompt_how_product_works="how Kilnmark works",
)

EDITIONS: dict[str, Edition] = {e.id: e for e in (PENTAHO, KILNMARK)}


class UnknownEdition(ValueError):
    """The edition named is not one this code knows."""


def resolve(name: str | None) -> Edition:
    """The edition called `name`. Exact, lower case; empty means default."""
    wanted = (name or "").strip()
    if not wanted:
        return EDITIONS[DEFAULT_ID]
    if wanted not in EDITIONS:
        raise UnknownEdition(
            f'Unknown edition "{wanted}". Known editions: {", ".join(EDITIONS)}.'
        )
    return EDITIONS[wanted]


def _chosen_name() -> str:
    from_env = (os.environ.get(ENV_VAR) or "").strip()
    if from_env:
        return from_env
    try:
        return MARKER_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


_current: Edition | None = None


def current() -> Edition:
    """This process's edition. Decided once: a bank does not change
    edition while it runs, and its database was opened as one."""
    global _current
    if _current is None:
        _current = resolve(_chosen_name())
    return _current


def _reset_for_tests() -> None:
    """Forget the cached edition. Tests that set the variable call this."""
    global _current
    _current = None


def owns_course(course_json: dict) -> bool:
    """Is a course with this course.json one of this edition's?

    A course with no key is the default edition's. A bank lists, reads and
    publishes only its own edition's courses, so two products' questions
    cannot be filed into each other's courses.
    """
    marked = str(course_json.get(COURSE_KEY) or DEFAULT_ID).strip() or DEFAULT_ID
    return marked == current().id
