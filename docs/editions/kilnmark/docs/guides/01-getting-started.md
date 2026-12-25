# Getting Started

## Opening the app

The Kilnmark Exam Bank is a Windows desktop app. Open it from its shortcut, or
from the **Questions** button in the Kilnmark Content Editor, which opens it on
the course you were editing: the Generate and Bank screens start on that course.

## The window

- **The side bar** holds the screens: Courses, Generate, Import and AI Chat
  (bringing questions in, and asking about the app), in blue; Bank, Report,
  Exam paper and Publish (working with them), in teal; Settings, Admin and
  Documentation (the app itself), in violet. The Bank entry shows how many
  questions the bank holds.
- **The status bar** along the bottom shows this app's version. If the
  interface and the backend ever report different versions, the Exam Bank part
  turns red: restart the app.

## What the colours mean

The same colour means the same thing on every screen:

| Colour | Buttons | Elsewhere |
| --- | --- | --- |
| Teal | The screen's main action, such as Save | The current screen in the side bar |
| Violet | Anything the AI does: rewrite, check, explanation, answer key, Generate, Ask | |
| Green | Adding or keeping: Add a distractor, Import, Save to the bank, Use this | A correct answer |
| Blue | Looking without changing: Refresh, Export, Check, Contents | |
| Red | Removing or rejecting: Remove, Delete, Reject, Stop | A distractor (a wrong answer), and problems that stop a save |

A filled button is a screen's main action; a tinted one with coloured text is
a secondary action of the same kind.

## Where the database, backups and courses live

- **The bank** is one SQLite database in your user profile:
  `%APPDATA%\com.kilnmark.exam-bank\db\exam_bank.db`. Settings shows the exact
  path. An uninstall never removes it. It is separate from any other edition's
  bank: a Kilnmark bank starts empty and never adopts another bank.
- **Backups** sit beside it in `db\backups\`, one file per backup, named with
  the time and a label.
- **The courses** are Kilnmark's courses. They are not kept in the Content
  Manager's own folder, so the bank is told where they are: by the Kilnmark
  Content Editor when its **Questions** button opens the bank, by the
  `PCM_COURSES_DIR` environment variable, or by the courses folder field in
  Settings. Settings shows the folder and lets you change it. The bank lists
  only the courses marked as Kilnmark's (`"edition": "kilnmark"` in the
  course's `course.json`).
