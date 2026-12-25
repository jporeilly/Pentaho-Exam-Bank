# Changelog

All notable changes to the Kilnmark Exam Bank are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project aims to follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.22.0]

### Added

- **The first Kilnmark edition.** The Kilnmark Exam Bank holds the exam
  questions for Kilnmark's courses. It begins at 1.22.0, the Exam Bank's
  version when this edition was first built.
  - It installs just for you or for everyone on the computer, as
    `kilnmark-exam-bank.exe`. Its bank is kept in
    `%APPDATA%\com.kilnmark.exam-bank`, starts empty, and is separate from
    any other edition's bank.
  - It lists only the courses marked as Kilnmark's, and learns where they are
    from the Kilnmark Content Editor, from the `PCM_COURSES_DIR` environment
    variable, or from Settings.
  - It adopts a course's exam, generates and imports questions, moves them
    through review, reports each exam against the bar for its level
    (Practitioner, Speciality or Certified), builds printed exam papers and
    shows how questions perform with real candidates.
  - Questions are written in British English. One that names another data
    product or uses its terms is held for review.
  - Publish writes the exam into the course's own `exam.json`. There is no
    Kilnmark course repository to push to yet, so the push is not available.
  - AI Chat answers from this app's own documentation.
