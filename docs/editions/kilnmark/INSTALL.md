# Install & Setup

Three ways to run the Kilnmark Exam Bank. Most people want the first. For what
the app does and why, see [`README.md`](README.md); for using it, see
[`HOW_TO_GUIDE.md`](HOW_TO_GUIDE.md).

- [1. Author: install it](#1-author-install-it)
- [2. Author: run it from a checkout](#2-author-run-it-from-a-checkout)
- [3. Developer: work on it](#3-developer-work-on-it)
- [What it connects to](#what-it-connects-to)
- [Troubleshooting](#troubleshooting)

---

## 1. Author: install it

Run `Kilnmark Exam Bank_<version>_x64-setup.exe`. The setup wizard offers
**just for me** or **for everyone on this computer**; installing for everyone
needs an administrator, so Windows asks for elevation. The program is
`kilnmark-exam-bank.exe`. It carries its own Python; nothing else needs
installing for the bank, import, export, the report and publishing.

Open it from its shortcut, or from the **Questions** button in the Kilnmark
Content Editor, which opens it on the course you are editing.

Everything the installed app keeps is per user, in
`%APPDATA%\com.kilnmark.exam-bank\`:

| Path | Holds |
| ---- | ----- |
| `db\exam_bank.db` | the exam bank (SQLite) |
| `db\backups\` | backups, from Admin → *Back up now*, and one taken before every restore |
| `config\config.json` | settings: your name, provider, model, the courses folder |

An uninstall never removes this folder: the bank is your work, and removing
the tool does not delete what was made with it.

The installer never ships a database: an installed app starts with an empty
bank and adopts the courses' exams (Courses → *Check courses for questions*).
The Kilnmark bank is separate from any other edition's bank. It never adopts
another bank, so it never begins holding another edition's questions.

### Telling the bank where the courses are

Kilnmark's courses are not kept in the Content Manager's own folder, so the
installer does not look for them. The bank learns where they are in one of
three ways:

- **From the Kilnmark Content Editor.** Its **Questions** button opens the
  bank and tells it which courses folder the editor is working in.
- **From the `PCM_COURSES_DIR` environment variable**, which names the courses
  folder.
- **From Settings.** The courses folder field shows the folder and can change
  it.

With none of these, the bank looks in the Kilnmark Content Editor's own
courses folder, and uses it when it holds a course.

The bank lists only the courses marked as Kilnmark's: `"edition": "kilnmark"`
in the course's `course.json`. A course without that mark is not shown.

---

## 2. Author: run it from a checkout

**Prerequisite:** Python 3.10 or newer on `PATH`, and [Node.js](https://nodejs.org)
for the first build of the interface.

Clone the Exam Bank's repository, set the edition, and in the checkout's
folder run:

```bat
set VITE_PCM_EDITION=kilnmark
install.bat
run.bat
```

`VITE_PCM_EDITION` chooses the edition, for the build of the interface and for
the app itself; `node scripts/with-edition.mjs kilnmark <command>` sets it for
one command. `install.bat` creates `venv\`, installs `requirements.txt`,
and lays down the `assets\` data directories. `run.bat` starts the app on port
7788 and opens it in a browser; the first run builds the interface, which
takes about a minute. It releases the port from any previous run first, and
repairs the venv if dependencies have gone missing.

A checkout run as the Kilnmark edition keeps its state in the repo's own
`assets\kilnmark\` (gitignored): the same layout as the table above. **It is a
different bank from the installed app's.** Set `PEB_STATE_DIR` to
`%APPDATA%\com.kilnmark.exam-bank` to point a checkout at the installed bank.

### Just the API

```bat
run-api.bat
```

Use this for only the API: driving it from a REST client, or developing the
front end. `PEB_API_PORT` overrides the port, and extra arguments pass through
(`run-api.bat --reload`). Or without the launcher:

```bat
venv\Scripts\python.exe -m exam_bank.api --port 9000
```

Interactive documentation is at `/docs` on whichever port it is using.

> The API has **no authentication**, so it binds loopback only. Anything that
> can reach it can read the bank, change it, and spend the machine's model
> time. `--host` refuses a non-loopback address unless you also pass
> `--allow-remote`.

---

## 3. Developer: work on it

Clone the Exam Bank's repository, and in the checkout's folder:

```bat
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe -m pytest -q
cd frontend && npm install && npx vitest run
```

Run each suite as the Kilnmark edition too:

```bat
node scripts/with-edition.mjs kilnmark venv\Scripts\python.exe -m pytest -q
cd frontend && node ../scripts/with-edition.mjs kilnmark npx vitest run
```

The repo root is the source root, so `exam_bank` imports as a package from
there. Do not add an `__init__.py` at the repo root: that makes the folder
above the checkout a source root.

**Building the installer:** `cd desktop && npm run dist:kilnmark` fetches the
vendored Python, builds the interface as the Kilnmark edition, stages the app
with this edition's documentation, runs the Tauri build and collects the
installer into `dist\` at the repo root. The build stops if a staged page uses
a word this edition does not allow. `docs/EDITIONS.md` says what an edition
decides and where each part reads it.

---

## What it connects to

| Thing | Needed for | Without it |
| ----- | ---------- | ---------- |
| **Kilnmark courses** folder | adopting, generating from and publishing to courses | no course sources or publishing; the bank, import and export still work |
| **An AI model** | Generate, AI rewrite, AI check, AI Chat | no AI; everything else still works |
| **git**, with a course repository | pushing a published exam on to learners | not available yet: publishing writes the course's `exam.json`, and the push is not offered |

**AI.** Ollama is the default, expected at `http://localhost:11434`. Install it
from <https://ollama.com> and pull a model: `ollama pull llama3.2:3b` is a
reasonable CPU-sized start. A hosted provider needs its key in the environment
(`ANTHROPIC_API_KEY` or `OPENAI_API_KEY`); the app never stores or shows a key.

**git.** There is no Kilnmark course repository to push to yet, so the push is
not available and the Publish screen says so. Publishing still writes the
exam into the course's own `exam.json`. A repository address can be set in
Settings when there is one.

**Product documentation.** Kilnmark has no product documentation server, so
AI Chat answers from this app's own documentation only, and nothing is sent
to a documentation site.

---

## Troubleshooting

**The status bar's Exam Bank version is red.** The interface and the backend
are different builds. Close the app completely and reopen it; if it
persists, reinstall.

**An installed app and a checkout show different questions.** They are two
banks: `%APPDATA%\com.kilnmark.exam-bank` and the checkout's
`assets\kilnmark\`. See
[running from a checkout](#2-author-run-it-from-a-checkout).

**The Courses screen is empty.** The bank has not been told where the courses
are, or the folder holds no course marked as Kilnmark's. See
[Telling the bank where the courses are](#telling-the-bank-where-the-courses-are).

**`run.bat` says dependencies are missing.** It repairs the venv itself. If it
cannot, delete `venv\` and re-run `install.bat`.

**A checkout shows a stale interface after an update.** Hard-reload (Ctrl+F5).

**A rename or delete fails with "device or resource busy".** A virus scanner
can scan the tree after a test run and briefly hold directories. It clears:
retry rather than force it.

**Tests pass but a checkout cannot find its data.** Check `PROJECT_ROOT`
resolves to the repo root:

```bat
venv\Scripts\python.exe -c "from exam_bank.utils.config import PROJECT_ROOT; print(PROJECT_ROOT)"
```
