# Glossary

The terms the Exam Bank's screens use, in alphabetical order.

## Adopt

Bring a course's exam questions into the bank, from the course's `exam.json`
(**Courses → Check courses for questions**, then **Adopt into the bank**).
Adopted questions arrive as drafts, with their ids and order kept.

## Apply+, Analyze+

The share of an exam's questions at a Bloom level of Apply or above, or Analyze
or above. Each certification bar sets a floor on both. See
[The Report](../guides/07-report.md).

## Bloom level

How deep a question goes, on Bloom's taxonomy: Remember, Understand, Apply,
Analyze, Evaluate, Create. Recall questions (Remember) are capped by the
certification bars; the deeper levels have floors.

## Certification

What a question is filed under in the bank: usually one per course's exam.
Generate, Import and Publish all ask for one.

## Certification bar

The minimum Bloom mix an exam must have for its certification level:

| Level | Apply+ | Analyze+ | Evaluate | Remember at most |
| --- | --- | --- | --- | --- |
| 1 Practitioner | 50% | 15% | 1% | 30% |
| 2 Speciality | 60% | 30% | 5% | 20% |
| 3 Certified | 70% | 40% | 15% | 15% |

A figure exactly on its line passes. A course with no level is not scored
against a bar.

## Content Editor, Content Manager

The **Kilnmark Content Manager** is the learner's app, which shows a course and
runs its exam. The **Kilnmark Content Editor** is where a course's pages are
written; its **Questions** button opens the Exam Bank on the course being
edited, and tells it where the courses are. The Exam Bank reads and writes the
courses in that folder, and lists only those marked as Kilnmark's.

## Course accreditation

What a course awards a learner who passes its exam. It is not a
certification, which is a set path of courses plus a proctored exam. In this
app, **Certification** is also the name of what a question is filed under.

## Course repository

Where learners' apps would fetch a course from, so that a published exam
reaches them without a new installer. There is no Kilnmark course repository
yet, so Publish writes the course's `exam.json` and the push is not available.
See [Publishing to a course](../guides/09-publishing.md#pushing-to-a-course-repository).

## Distractor

A wrong option: plausible, wrong, and about the length of the correct answer.
See [How a question is written](../writing/01-how-a-question-is-written.md).

## Draw

How many questions one attempt at an exam takes from its pool, at random:
`questionsPerAttempt` in the course's `exam.json`.

## Draw headroom

How much bigger the pool is than one draw, as a share of the pool:
(pool − draw) ÷ pool. Drawing 20 from 30 gives 33%. With no headroom every
candidate sits the same paper, and one sitting exposes the whole pool.

## `exam.json`

A course's exam: its questions, pass mark, draw size and description, in the
course's folder. The Content Manager reads it; the Exam Bank adopts from it and
publishes to it.

## Explanation

Shown to the candidate after the exam: why the correct answer is right, in
one to three paragraphs with the key terms in bold. It does not discuss the
wrong options. See [the explanation](../writing/01-how-a-question-is-written.md#the-explanation).

## Key

The correct answer, or answers, of a question.

## Multi-select

A question with more than one correct answer. It asks for them in its own
words ("Which two …?"); the Content Manager adds *(Choose two)*, and a
candidate scores only by choosing exactly the right set.

## Nearest neighbour

A question's most similar other question in the same exam, with a similarity
score from 0 to 100%. The Report shows it for every question; see
[Question similarity](../guides/07-report.md#question-similarity).

## Pass mark

The percentage an attempt must reach to pass, set in `exam.json`.

## Pool

Every question in a course's exam, from which each attempt draws.

## Publish

Write the bank's questions for a course into its `exam.json`, replacing the
pool with the questions of the chosen statuses. The **push** that would send
it on to a course repository is not available yet. See
[Publishing to a course](../guides/09-publishing.md).

## Question id

A question's durable key: `<course>-m<module>-q<question>`, as in `abc-m3-q7`
(the course whose token is `abc`, module 3, question 7). The Content Manager
records results and saved attempts against it. The bank gives every question
it files into a course an id in this format; see
[Generating questions](../guides/03-generating.md#filed-like-the-courses-own-questions).

## Scenario

One to three statements that set the scene for a question: a real working
situation, never a question itself.

## SME Review

Waiting for a subject-matter expert (SME) to review. The statuses a question
moves through are Draft, SME Review, Revised, Approved, Rejected and Retired;
see [Review](../guides/06-review.md).
