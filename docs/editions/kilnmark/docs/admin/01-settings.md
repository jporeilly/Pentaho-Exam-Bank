# Settings

**System → Settings**, section by section, in the order the screen shows them.

- **Who you are**: your name, stamped on every review action so the history
  says who approved what.
- **The model**: the provider and model used by Generate, AI rewrite, AI check
  and AI Chat. For Ollama, its URL and context window; for a hosted provider,
  whether its API key is present. Keys are read from the environment
  (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`) and never stored or shown.
- **GPU advice** (Ollama): what this machine's GPUs can run, read from
  `nvidia-smi` and Ollama: the cards, whether the saved model fits on ONE card
  (a model that does not is spread over the cards or onto the CPU and runs
  several times slower), which of your pulled models fit, and how much of a
  loaded model is on the CPU. Each model's need is estimated from its size;
  **Check again** re-reads it after you pull or load one.
- **Where things are**: the courses folder, and the database and config file
  paths. See [The courses folder](#the-courses-folder) below.
- **Export and backups**: see below.
- **Quality**: how alike two questions must be before import calls them
  duplicates. It runs from 0 to 1; higher is stricter.
- **Defaults**: how many questions the Bank shows to a page, and the default
  difficulty and Bloom level.

A setting governed by an environment variable is shown but cannot be edited
here, and names the variable. Press **Save**; *Saved* confirms it.

There is no product documentation section: Kilnmark has no documentation
server, and AI Chat answers from this app's own documentation only.

## The courses folder

Kilnmark's courses are not kept in the Content Manager's own folder, so the
bank is told where they are. It takes the folder from the Kilnmark Content
Editor when the editor's **Questions** button opens the bank, from the
`PCM_COURSES_DIR` environment variable, or from this field. With none of
these it looks in the editor's own courses folder. The Courses screen lists
only the courses in that folder marked as Kilnmark's (`"edition": "kilnmark"`
in the course's `course.json`).

There is no Kilnmark course repository to push a published exam to yet, and
Settings has no field for one; see
[Publishing to a course](../guides/09-publishing.md#pushing-to-a-course-repository).

## Export and backups

- **Default export format**: what the Bank's **Export** offers first, and what
  auto-export writes: CSV, JSON, QTI 2.1, Moodle XML, plain text or Word.
- **Export folder**: where auto-export writes. It is created the first time
  it is needed.
- **Export the whole bank to that folder after each change**: a couple of
  seconds after the last change (an edit, a status move, a delete, an import,
  a commit from Generate, a course sync, a restored backup), the whole bank is
  written to the folder in the default format, replacing the previous copy:
  `exam-bank.csv`, `exam-bank.json`, `exam-bank-qti.xml`,
  `exam-bank-moodle.xml`, `exam-bank-text.txt` or `exam-bank.docx`. It is a
  copy for people and tools outside the app. The line under the switch names
  the file and says when it was last written, or why it could not be.
- **Back up the bank automatically**, **Every (hours)**, **Keep the newest**:
  see [Backups](02-backups-and-deletion.md).
