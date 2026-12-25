# Troubleshooting

**The Exam Bank version in the status bar is red.** The interface and the
backend are different builds. Close the app completely and open it again; if it
persists, reinstall.

**The Courses screen lists no courses.** The bank has not been told where the
courses are, or the folder holds no course marked as Kilnmark's
(`"edition": "kilnmark"` in the course's `course.json`). Open the bank from
the Kilnmark Content Editor's **Questions** button, or set the courses folder
in Settings.

**The app says two courses folders disagree.** The app was opened for a course
from one courses folder while Settings points at another. Fix the courses
folder in Settings.

**"No AI model is configured."** Choose a provider and model in Settings.

**"The model did not return a usable question."** Try again, or a larger model.

**A question is held with "Names another product or uses its terms".** Its
wording names another data product, or uses a word that belongs to one. Reword
it in Kilnmark's own terms and save it.

**A sync shows questions as Changed.** They were edited in the bank after they
came from the course, or moved along the course order to make room for a new
question. They are left alone unless you tick *Replace*, and publishing the
course brings them level.

**Publish is refused.** The plan says why: too few questions for the draw with
the chosen statuses. See [Publishing to a Course](../guides/09-publishing.md).

**The push cannot be ticked on the Publish screen.** There is no Kilnmark
course repository to push to yet. Publishing still writes the exam into the
course's own `exam.json`.

**AI Chat says nothing covers the question.** This app's documentation had
nothing on it, so the model was not asked. Try the words the screens use:
"draw" rather than "number of questions", "publish" rather than "upload".
AI Chat answers about the Exam Bank, not about Kilnmark itself.
