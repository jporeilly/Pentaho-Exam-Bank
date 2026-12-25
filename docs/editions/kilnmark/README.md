# Kilnmark Exam Bank

Holds the exam questions for Kilnmark's courses in a reviewable bank: adopts a
course's exam, lets you generate, review and edit questions, reports each exam
against the bar for its level, and publishes the approved questions back into
the course.

An **authoring tool for the author's machine.** It is never shipped to a
learner's machine: the questions it produces are, the app is not.

It is a Windows desktop app: a Tauri shell over a FastAPI backend and a React
interface, with its own Python, installed just for you or for everyone on the
computer. For how to use it, see [`HOW_TO_GUIDE.md`](HOW_TO_GUIDE.md) and the
pages under `docs/`, which the app shows under **System → Documentation** and
**AI Chat** answers from. For installing it, see [`INSTALL.md`](INSTALL.md).

Its sibling tools are the **Kilnmark Content Editor**, where a course is
written, and the **Kilnmark Content Manager**, the learner's app.

## What it is for

A course's exam lives in its `exam.json`, in the course's own folder. The
Content Editor deliberately edits only the delivery and grading settings in
it, so without this app nothing owns the questions, and a pool, once written,
could not practically be changed.

This app is the other half. It **adopts** a course's existing questions, lets
you work on them, and hands them back untouched in every respect you did not
mean to change.

| Owner | Keys in a course's `exam.json` |
| ----- | ------------------------------ |
| **Content Editor** | `title`, `description`, `passMark`, `questionsPerAttempt`, `shuffle`, `webhookUrl`, `webhookSecret`, `intake` |
| **Exam Bank** | `questions`, and the numerals inside `description` |

Two writers, one file, no overlapping keys.

## Where questions come from

| Source | How |
| ------ | --- |
| **An existing course exam** | Courses → *Check courses for questions* → *Adopt into the bank*. Ids, order and citations are kept. |
| **A Kilnmark course** | Generate: a course's lab guides, a whole course or one lab, written into questions by the configured AI model. |
| **A file** | Import: CSV, Excel, QTI 2.1, Moodle XML, plain text, a course `exam.json`, or this bank's JSON export. |

A generated question is anchored to the course: the model quotes the passage
showing its topic is taught there (`key_source_text`). That checks the
question is on the syllabus, not that its answer is right. Every question
needs a human read before it is approved.

## What it does

- **Adopt** a course's exam, and re-sync it later without overwriting edits
  made in the bank unless you ask.
- **Generate** scenario-based questions with control over single- and
  multi-select shapes, Bloom's levels and difficulty, and review them before
  anything is saved.
- **Edit and review**: a lifecycle of `draft → sme_review → revised →
  approved`, with `rejected` and `retired` beside it. An approved question can
  be sent back to review or to draft when it changes. Every transition is
  logged with who, when and why, and every field edit with its old and new
  value.
- **Guard the form**: the editor notes a scenario that asks a question, a
  question that opens with statements, and a stray "Choose …" count, as you
  type. AI rewrite is told the same form, and says when it broke it.
- **Guard the wording**: questions are in British English, and one that names
  another data product or uses its terms is held for review.
- **Report** each exam against the bar for its level: Bloom depth, scenario
  coverage, draw headroom, the review pipeline, findings to act on, and how
  alike its questions are (each question's nearest neighbour, near-duplicates
  flagged).
- **Publish** the approved questions into a course's `exam.json` as a merge.
  There is no Kilnmark course repository to push to yet, so the push that
  would follow is not available, and the Publish screen says so.
- **Print** a topic-weighted PDF exam paper, and **export** to QTI 2.1, Moodle
  XML, DOCX, CSV, JSON and text.
- **Back up and restore** the bank, and delete in bulk with a count first.

## Screens

| Screen | Contents |
| ------ | -------- |
| **Courses** | Kilnmark's courses and their pools; adopt their exams into the bank |
| **Generate** | Write questions from a course with the AI model, then choose which to keep |
| **Import** | Bring questions in from a file, with a gradeability and duplicate check first |
| **AI Chat** | Ask about the app; answers come from this app's docs, with their sources |
| **Bank** | Search and filter the questions; edit, save, AI rewrite, check, explanation and answer key, move through review |
| **Report** | One exam at a time against the bar for its level, with question similarity |
| **Exam paper** | A printable, topic-weighted PDF exam |
| **Publish** | Write the questions into a course |
| **Settings** | Your name, the AI provider and model, folders, defaults, thresholds |
| **Admin** | Backups and restore; bulk deletion |
| **Documentation** | This guide, page by page: sections, search, and a table of contents per page |

## Question model

- **Scenario**: one to three statements that set the scene. Never a question.
- **Stem**: only the question, ending in "?". No statements before it and no
  "(Choose …)" count: the course adds its own from the number of correct
  answers, and publishing removes any that is left in a stem.
- **Key(s)**: the correct answer or answers: true, and about the concept.
- **Distractors**: plausible wrong answers of similar length to the key; never
  "All of the above".
- **Explanation**: addresses every choice by its text rather than its letter,
  because choices are shuffled.
- **`key_source_text`**: for a generated question, the passage showing its
  topic is taught. Internal; never shown to a candidate.
- **Metadata**: topic, difficulty, Bloom's level, certification, status, tags,
  provenance, and `pool_order` when the question came from a course pool.

## Round-tripping a course

A course pool carries three things that are easy to destroy and hard to notice:

- **Question ids are durable external keys.** The Content Manager puts them in
  the results payload it posts to the webhook, and keys an in-progress attempt
  on the ids it dealt. Every course's ids read the same way,
  `<course>-m<module>-q<question>` (`abc-m3-q7` for a course whose token is
  `abc`), which the Content Manager's `verify-course` enforces; the bank files
  every question it adds to a course into that format and keeps an id that
  already fits. Renaming one orphans its recorded results, so it happens only
  when the id no longer says where the question is filed (see
  [Generating questions](docs/guides/03-generating.md#filed-like-the-courses-own-questions)).
- **The `source` citation is richer than the module name.** A generated
  question's citation reads *course title: section | page*.
- **Order decides what gets asked** in a pool that draws N questions with
  shuffle off.

All three survive adoption and publishing, covered by
`tests/test_pcm_roundtrip.py`. Publishing merges into the course's existing
file, so the Content Editor's keys, `intake` included, are left as they are.
The one thing a round trip changes on purpose is a "(Choose …)" count in a
prompt, which is dropped.

## Export formats

| Format | Use |
| ------ | --- |
| **Course `exam.json`** | A course's exam, single- and multi-select |
| **QTI 2.1** | Canvas, Blackboard and other standards-compliant LMSs |
| **Moodle XML** | Moodle |
| **PDF** | Printed exam papers with cover page, topic sections and answer key |
| **DOCX** | Formatted Word document with colour-coded answers |
| **CSV / JSON** | Full round trip: every field preserved and restorable |
| **Text** | Printable study guide with shuffled choices |

## What it connects to

| Thing | For | Without it |
| ----- | --- | ---------- |
| **Kilnmark courses** folder | adopting, generating from and publishing to courses | no course sources or publishing; the bank, import and export still work |
| **An AI model**: Ollama (local, free), or a hosted provider with its API key | Generate, AI rewrite, check, explanation and answer key, AI Chat | no AI; everything else still works |
| **git** and a course repository | pushing a published exam on to learners | not available yet: there is no Kilnmark course repository, and publishing writes the course's `exam.json` |

Kilnmark's courses are not kept in the Content Manager's own folder, so the
installer does not look for them. The bank learns where they are from the
Kilnmark Content Editor when its **Questions** button opens the bank, from the
`PCM_COURSES_DIR` environment variable, or from the courses folder field in
Settings. With none of these it looks in the editor's own courses folder. It
lists only the courses marked as Kilnmark's: `"edition":
"kilnmark"` in the course's `course.json`. **No resolved course slug is ever
cached**: a stored slug can quietly stop resolving when a course is renamed,
so a slug is looked up each time it is used.

AI Chat answers from this app's own documentation only: Kilnmark has no
product documentation server for it to search.

## Layout

```
(the repository root)
|-- install.bat, run.bat, run-api.bat   # Run from a checkout (see INSTALL.md)
|
|-- exam_bank/                   # The package (the repo root is the source root)
|   |-- __init__.py              #   __version__: the source of truth
|   |-- edition.py               #   which edition this is, and what follows from it
|   |-- core/                    #   Business logic, no UI
|   |   |-- bank.py              #     SQLite store, Question/Certification, the lifecycle
|   |   |-- course_sync.py       #     adopting and re-syncing course exams
|   |   |-- publisher.py, distribution.py  # publish into a course; push to a course repository
|   |   |-- report.py            #     the Report's arithmetic and the certification bars
|   |   |-- similarity.py        #     each question's nearest neighbour within its exam
|   |   |-- stem_text.py         #     the question form: counts, scenarios, statements
|   |   |-- question_generation.py, generation_prompts.py, question_refinement.py
|   |   |-- question_importer.py #     CSV/JSON/Excel/QTI/Moodle/text/exam.json import
|   |   |-- exporter.py          #     every output format
|   |   |-- exam_builder.py      #     topic-weighted PDF exam papers
|   |   `-- pcm_reader.py        #     reads a course's guide.md as sections
|   |-- api/                     #   FastAPI over core, and the app's only surface
|   `-- utils/config.py          #   settings, and where state lives
|
|-- frontend/                    # React + Vite; built into dist/, served by the API
|-- desktop/                     # The Tauri shell and the Windows installer build
|-- docs/                        # The guide; docs/editions/kilnmark holds this edition's pages
|-- icons/                       # The app icon; see "The icon" below
|-- scripts/                     # bump.py (versions), migrate_pcm_exams.py, changelog.py
`-- tests/                       # pytest; the frontend's tests live beside its sources
```

The repo root is the source root, so `exam_bank` imports as a package from
there. **Do not add an `__init__.py` at the repo root**: that makes the folder
above the checkout a source root, and the folder's name load-bearing.

One code base builds every edition. The Kilnmark edition is chosen by the
`VITE_PCM_EDITION` environment variable (`kilnmark`) in a checkout, and by the
installer build for an installed copy. `docs/EDITIONS.md` says what an edition
decides.

## The icon

The Kilnmark Exam Bank's icon is an orange tile with a white capital K. What
separates it from its sibling tools is the **badge**: a marked exam paper, a
page with a rule and a tick.

The icon files are **committed artifacts** in
`desktop/src-tauri/icons/kilnmark/`, named from
`desktop/src-tauri/tauri.kilnmark.conf.json`. Nothing in this repository draws
them: the one drawing lives in the Content Manager's `scripts/make-icons.py`
(`--brand kilnmark --badge exam`), so the tools' icons cannot drift apart.

### The installer wizard

The setup wizard has its own two bitmaps in the same folder,
`nsis-header.bmp` and `nsis-sidebar.bmp`, named from
`tauri.kilnmark.conf.json`. They are committed artifacts for the same reason
the icon is, and come from the same generator.

Without these keys the wizard ships stock artwork, which looks like a
different product. Nothing fails; the wizard just stops being ours.

## Development

```bat
venv\Scripts\python.exe -m pytest -q
cd frontend && npx vitest run
```

Run each suite as the Kilnmark edition too:

```bat
node scripts/with-edition.mjs kilnmark venv\Scripts\python.exe -m pytest -q
cd frontend && node ../scripts/with-edition.mjs kilnmark npx vitest run
```

The version this edition begins at is in [`VERSION.md`](VERSION.md); the
history is in [`CHANGELOG.md`](CHANGELOG.md). This file deliberately carries no
version number: one more place to update is one more place to drift.

## Licence

Internal tool: not for distribution.
