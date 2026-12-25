# How a Question Is Written

Every question in the bank follows one form, the same one the courses use: a
scenario, a question, the options, and an explanation.

## The scenario

One to three *statements* that set the scene: a real working situation, who
is involved and what they are dealing with. A scenario is never a question and
never ends in "?". It gives the question the context it needs without giving
away the answer, and never mentions the course, a lab or a workshop.

> A designer adds a files source for a supplier's delimited files. The files
> have no header row.

## The question

Only the question: one direct question ending in "?". No statements in front
of it, because they belong in the scenario, and no "(Choose one)": the course
counts the correct answers and adds that itself, as *(Choose one)* or
*(Choose two)*. A multi-select question says how many it wants in its own
words: "Which two …?".

> Which setting makes Kilnmark read the first row as data?

## The options

The correct answer (or answers) and the distractors. Distractors are plausible
and wrong: a common misconception, a neighbouring feature, a partial truth.
They are about the same length as the correct answer, so length gives nothing
away. Never "All of the above" or "None of the above".

## The explanation

Shown after the exam. It says why the correct answer is right, and nothing
else: it teaches the idea the question turns on, and it does not go through
the wrong options or label them "Correct" and "Incorrect". A multi-select
question explains each of its correct answers.

- One to three short paragraphs. A blank line starts a new paragraph.
- The one to three key terms in **bold**: the feature, setting or idea the
  answer turns on. Bold phrases, never whole sentences.
- An answer is named by what it says, never by a letter, because the options
  are shuffled.
- Only when the question is about the order or routing of nodes, a flow line
  as a paragraph of its own: Kilnmark's node names joined by arrows,
  Read a table or file → Sort rows → Write to a table or file. Most
  explanations have none. An AI proposal says so when its flow names
  something that is not a Kilnmark node, or draws more than one. The printed
  exam paper prints the arrow as `->`.
- Only when the question is about code - a pipeline's or a flow's YAML, an
  expression, a regular expression, SQL or JSON - a code block showing the
  piece the answer turns on: at most one, at most eight lines, and only code
  the question gives or a minimal sample of what it describes:

  ````
  The wildcard reads every element of the array:

  ```json
  {"customers": [{"region_code": "N"}, {"region_code": "S"}]}
  ```
  ````

  A proposal says so when a code block sits outside the explanation, when
  there is more than one, when one runs past 12 lines, or when a `json`
  block does not parse.

> A **header row** is the first row of a delimited file, and a files source
> reads it as the column names by default.
>
> Turning the **`header`** setting off makes Kilnmark read that first row as
> data, which is what a file without one needs.

The editor shows the explanation under its field the way candidates will see
it. An AI proposal (rewrite or explanation) says so when its explanation
still labels options or names one by its letter. The course shows the
paragraphs and the bold as written.

## The house style

Everything on this page is the house style: the template every question is
written to. The rules the AI is given are the same rules, word for word.
**The house style** panel shows them, on the Generate screen and on the
Bank's **AI rewrite all**, read live from the prompts the model gets, so the
panel and the model can never disagree. New questions are generated to it,
and **AI rewrite** (one question or the whole Bank) brings older questions to
it.

## Quotes, names and punctuation

One rule for each job quotation marks used to do:

| What | How | Not |
|---|---|---|
| A column, table, key, file, path, parameter, expression or typed value | `region_code`, `crm.customers`, `on_fail: quarantine`, `${status}`, `GB` | 'region_code' |
| A Kilnmark node, page, tab or button | Its name as Kilnmark shows it, plain: Quality gate, Remove duplicates, Select columns | 'Quality Gate' |
| An ordinary word or a number | Plain: sales records, a price of 49.99 | 'sales' records, `49.99` |
| Words quoted exactly as written, such as an error message | Double quotes | Single quotes |

And:

- Straight quotes and apostrophes, never curly ones; no contractions
  (does not, cannot).
- British spelling (normalise, behaviour, colour, catalogue), except in code
  and in a name written exactly as it appears.
- The answers to one question share one form: all sentences ending in a
  full stop, or all short phrases without one. Formatting never singles out an
  answer: if the correct answer has `code`, the wrong ones use it too, or
  none does.
- No comma before "and" at the end of a list (columns, rows and nodes). Numbers one to nine in words,
  10 and above in digits, and digits for any value or anything with a unit
  (5 GB).
- Kilnmark only. A question never names another data product or uses its
  terms. The app's checks hold one that does for review, with the reason
  *Names another product or uses its terms*.

Kilnmark's node names are its own: sentence case, "Quality gate" not
"Quality Gate".

The AI is given these rules, and the app applies the mechanical ones to
whatever the AI proposes, before you see it: curly quotes straightened,
contractions written out, a Title Case node name put back to Kilnmark's,
quotes taken off a node name, a quoted name or path put in code, a bare number
taken out of code, and code taken off a correct answer when no wrong answer
has any. What needs a reader - quotes left around a word that may be a key or
an ordinary word, an ordinary word put in code, a contraction such as "it's" -
appears as a note on the proposal.

## Formatting

Three kinds, and only these: **bold**, *italic* and `code`. Use code for an
exact name or value - a table (`crm.customers`), a parameter (`${status}`),
a column or a path - as set out above. Bold is for an explanation's key terms;
italic, sparingly, for the one word a question turns on (*not*, *first*,
*only*).

They are stored as markers in the text, the way they are typed: `**bold**`,
`*italic*`, `` `code` ``. The editor's buttons and Ctrl+B / Ctrl+I write them
for you. Because they are plain text, they travel with the question:

- **The course** draws them in the exam.
- **Word, QTI and Moodle** exports carry them as real bold, italic and code.
- **CSV and JSON** keep the markers, so a round trip loses nothing.
- **Plain text** and the **printed exam paper** show the words without them.

A **code block** in an explanation goes the same way: the editor's card, the
course and Moodle draw it as code, Word sets it in Consolas, the printed paper
in Courier, plain text indents it four spaces, and CSV, JSON and the course's
exam.json keep the fences. The editor's **{ }** button (Explanation only) puts
the selection between fences.

An asterisk that is not formatting stays an asterisk: `price * quantity`,
`$.orders[*]`, `industrial/*/sensor` and `*.csv` are left alone, and
underscores never format. To show a literal `**` pair, put a backslash in
front of each asterisk (`\*`).

## When a question breaks the form

The editor checks the scenario and the question as you type, and shows a note
in amber when either breaks the form: a scenario that asks a question, a
question that opens with statements, two questions in one, or a "Choose …"
count. The notes are advice: they never stop a save. AI rewrite is told the
same form, and says when its proposal broke it. Publishing removes a
"Choose …" count from any question that still has one, so it can never reach a
learner twice.
