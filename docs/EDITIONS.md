# Editions

One code base builds an Exam Bank for more than one product's courses.
The Content Manager and the Content Editor build the same way, on the
same switch. There are two editions today: `pentaho`, the default, and
`kilnmark`.

**Never write a product's name into a component, a route, a prompt or a
check.** Add a field to the edition and read it from there. A ratchet
test on each side counts the lines that still break this and fails when
the count goes up.

## Choosing the edition

`VITE_PCM_EDITION` decides, for the pages and the back end alike. Unset
means the default edition. A name that is no edition is an error, never
a quiet fall back.

```powershell
node scripts/with-edition.mjs kilnmark npm --prefix frontend run build
```

```powershell
node scripts/with-edition.mjs kilnmark python -m exam_bank.api
```

An installed bank has no shell to set a variable in, so the installer
build writes the name into `exam_bank/edition.txt` in the staged copy
(`desktop/scripts/stage-app.ps1`). The staging refuses pages that were
built as another edition: it looks for the edition's own name in the
built page's title.

## Where each half reads it

| Half | File | Read through |
| --- | --- | --- |
| Back end | `exam_bank/edition.py` | `edition.current()` |
| Pages | `frontend/src/editions.ts` | `edition` in `frontend/src/edition.ts` |
| Setup wizard | `desktop/src-tauri/nsis/kilnmark-hooks.nsh` | `PEB_EDITION_*` names, defaults in `hooks.nsh` |
| Shell | `desktop/src-tauri/tauri.kilnmark.conf.json` | an overlay on `tauri.conf.json` |

## What an edition decides

- **Names.** The app, the editor and the manager it speaks of, the
  product the courses teach.
- **Its own bank.** The installed shell keeps the bank under the
  edition's identifier (`%APPDATA%\com.kilnmark.exam-bank`), and a
  checkout run as another edition keeps its state in
  `assets/<edition id>`. Two editions never share a database.
- **No adopted bank.** Only the default edition adopts a bank from the
  old home-folder location. Any other starts empty.
- **Its own courses.** A bank lists only courses whose `course.json`
  carries its edition (`"edition": "kilnmark"`; no key means the default
  edition). The default edition finds its courses in the manager's own
  folder. Any other is told: `PCM_COURSES_DIR`, the editor's handover
  when its Questions button opens the bank, the editor's own courses
  folder, or Settings. It never reads `<manager>/courses`.
- **Publish.** The course's own exam file is written in every edition.
  The push to a course repository needs one: the Kilnmark edition has
  none yet, so the push says so and does nothing.
- **Product documentation.** An edition with no documentation server
  starts with that connection off, shows no controls for it, and never
  falls back to another product's site.
- **Words.** The prompts, the worked example, the component names, the
  spelling (British for Kilnmark), the citation's separator, the level
  names, and the words a question may never use. The gate holds a
  question that uses one.
- **The guide.** `docs/editions/<id>/` mirrors the served documents and
  holds the pages that differ; `omit.txt` there lists the pages the
  edition does not show. A checkout applies both rules when it reads the
  guide (`exam_bank/core/docs.py`); an install is laid out flat with only
  its own edition's pages, and the staging sweeps them for forbidden
  words.
- **The setup wizard.** Its name, program file, identifier, icons,
  wizard pictures, registry key and install mode.

## How the Content Editor finds the bank

The editor's Questions button reads the default value of the edition's
key, `SOFTWARE\Kilnmark\ExamBank`, and expects an install folder that
holds `kilnmark-exam-bank.exe`. The Kilnmark installer offers an install
for one person or for everyone, and writes the key in the hive of the
install that was chosen (`SHCTX` in the hooks). The editor reads the
person's own hive first, then the machine's.

When the editor opens the bank it sends the course (`PEB_COURSE`), the
manager's folder (`PCM_REPO`) and the courses folder it is working in
(`PCM_COURSES_DIR`). The Kilnmark bank uses the last one.

## Building the Kilnmark installer

From `desktop/`:

```powershell
npm run dist:kilnmark
```

The overlay runs the page build and the staging as the Kilnmark edition
by itself. The installer lands in `dist\` at the repository root.

## Icons and wizard pictures

Drawn by the Content Manager's `scripts/make-icons.py --brand kilnmark
--badge exam` and committed under `desktop/src-tauri/icons/kilnmark/`,
as the default edition's are. Nothing in this repository draws them.

## Tests

Run every suite as both editions before a commit.

```powershell
python -m pytest -q
```

```powershell
node scripts/with-edition.mjs kilnmark python -m pytest -q
```

From `frontend/`:

```powershell
npx vitest run
```

```powershell
node ../scripts/with-edition.mjs kilnmark npx vitest run
```

What the tests hold to:

- **The default edition's words do not move.** Its prompts and messages
  are pinned byte for byte in `tests/fixtures/default_edition_texts.json`
  (`tests/test_edition_words.py`).
- **A test of the default edition's words or of how it finds its courses
  carries `@pytest.mark.default_edition`** and is skipped in a run as
  another edition. `own_course(...)` in `tests/conftest.py` writes a
  course the running edition's bank can see.
- **What another edition says is tested in `tests/test_edition_words.py`
  and `tests/test_edition.py`**, which switch the edition for themselves
  and so run in both runs.
- **A ratchet counts the default product's name** in `exam_bank/**/*.py`
  outside `edition.py` and its names list (`PRODUCT_NAME_CEILING`). The
  pages have the same in `frontend/src/edition.test.ts`. Lower a ceiling
  when a line goes; never raise one.

## Not done yet

- `desktop/scripts/verify-install.ps1` checks the default edition's
  install only.
- There is no seeded Kilnmark installer.
- The Accreditation screen is the default edition's only: the vendored
  drawing code carries that edition's seal.
- The results service (the script that receives exam results) has one
  secret name. A second edition's service needs its own before it is
  set up.
- The Kilnmark names list (`exam_bank/core/kilnmark_names.py`) holds the
  nodes of release 0.2.4. Add the nodes of a later release when a course
  moves to it.
- `scripts/bump.py` does not know the Kilnmark edition's own `VERSION`
  and `CHANGELOG` pages under `docs/editions/kilnmark/`.
