# Courses: Adopting a Course's Exam

The **Courses** screen lists Kilnmark's courses, with the size of each
course's exam pool. **Contents** on a row shows the course's labs and the
sections a question could be generated from; a section marked *truncated* is
longer than the configured model can read in one go.

Only the courses marked as Kilnmark's are listed: `"edition": "kilnmark"` in
the course's `course.json`. The bank learns where the courses are from the
Kilnmark Content Editor when its **Questions** button opens the bank, from the
`PCM_COURSES_DIR` environment variable, or from the courses folder field in
[Settings](../admin/01-settings.md). If the list is empty, check that folder.

To bring a course's exam questions into the bank:

1. Press **Check courses for questions**. Nothing is written yet: you get a
   table with, for each course, how many questions are **New**, **Changed**
   (edited in the bank since they came in), already **In bank**, and
   **Refused**.
2. Read the **Notes** column. A refused id is one that two courses both use.
   The bank keys questions by id, so adopting both would overwrite one with the
   other. A question the bank cannot grade (no correct answer, a distractor
   identical to the answer) is listed rather than adopted.
3. Press **Adopt into the bank**. New questions arrive as drafts.

Questions you have edited in the bank are **not** replaced by the course's
wording unless you tick *Replace the N questions edited here with the course's
version*. Their review status is kept either way.
