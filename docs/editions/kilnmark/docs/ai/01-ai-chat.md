# AI Chat

**Content → AI Chat** is a conversation with the configured model about how
the Kilnmark Exam Bank works: how to adopt a course's exam, what a figure on
the Report means, how to send a question back for review.

## Where the answers come from

Each question is first searched in **this app's documentation**: the pages
under **System → Documentation**. Kilnmark has no product documentation
server, so no other site is searched.

The model is given what the search found, told to answer only from it, and
told to cite what it used. If the search finds nothing, the model is not asked
at all, and the reply says what was searched and that nothing covered the
question. An answer from outside the documentation would read exactly like
one from inside it.

AI Chat does not answer questions about Kilnmark itself. For a fact a
question turns on, read the course's own pages.

## The answer as it is written

The sources are listed as soon as the search is done, and the answer then
appears as the model writes it, rather than all at once when it has finished -
which on a local model can take a minute. **Stop** ends it there: what was
written stays on screen, marked *Stopped before it finished*, and is not sent
back with a follow-up question. With Ollama, stopping also stops the model
working on it.

## Sources under an answer

Every answer lists what the model was given, numbered the way the answer cites
it: **A1, A2 …** are pages of this app's documentation. Pressing one opens
that page in **Documentation**, at the heading the section came from.

A source the answer does not cite is shown fainter: the model was given it and
did not use it. Pressing a number inside the answer's text opens that source.

## Follow-up questions

Earlier turns of the conversation go to the model with each new question, so a
follow-up such as "and for a draft?" has something to follow. A short
follow-up is also searched together with the question before it, which is what
finds the right pages for it.

**New conversation** clears the conversation. Until then it is kept on this
machine, in the app's own storage: it is not in the bank and not in backups.

## What leaves this machine

- Nothing is sent to a documentation site: the search is of the pages
  installed with the app.
- The conversation and the documentation found for it go to the model. With
  Ollama that is this machine or the server named in Settings; with Anthropic
  or OpenAI it is their hosted service.

## Treat it as a second opinion

The model can misread a source or join two facts that do not belong together.
Before you rely on an answer, open the source it cites and check it. That is
what the numbers are for.
