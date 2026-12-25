# Version

**The Kilnmark Exam Bank begins at 1.22.0.**

That is the Exam Bank's version when the Kilnmark edition was first built: one
code base, with one edition for each product's courses. The Kilnmark edition
takes the app's version number, so its first version is 1.22.0 and there is no
earlier Kilnmark version.

The version of an installed copy is in the status bar along the bottom of the
window.

## What the first edition is

A Windows desktop app that holds the exam questions for Kilnmark's courses. It
adopts and generates questions from a course's content, holds them in a bank
with a review lifecycle, reports each exam against the bar for its level, and
publishes the approved questions into the course's own `exam.json`. It exports
to QTI 2.1, Moodle XML, CSV, DOCX and PDF exam papers, and answers questions
about itself from its own documentation.

## What comes next

From here this is ordinary semantic versioning against the installed app: a
minor version for a feature an installed copy did not have, a patch for a fix.
What changed in each version is in [`CHANGELOG.md`](CHANGELOG.md).
