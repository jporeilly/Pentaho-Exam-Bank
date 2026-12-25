"""The edition's words, applied in the few places a sentence is put together.

``exam_bank/edition.py`` says what each edition calls things. This module is
where the back end uses the parts that are not a plain name: the dash a
sentence is written with, how a citation is joined and taken apart, what a
course level is called, and why the product's documentation is not being
searched.

One pair of functions for each, so what builds a text and what reads it back
cannot disagree: a citation joined with one edition's separator and split on
another's would name no lab. (Reading also takes the em dash, which joined
every citation before an edition had a separator of its own.)
"""

from __future__ import annotations

from .. import edition

#: The dash the default edition's sentences are written with in the code.
EM_DASH = " \u2014 "

#: Between a course's title and the rest of a citation, in every edition.
COURSE_SEPARATOR = ": "


# --- dashes -------------------------------------------------------------------


def dashed(text: str) -> str:
    """A sentence written here with an em dash, as this edition writes it.

    The default edition's text is returned as it is. An edition whose text
    never uses an em dash gets its own dash in its place.
    """
    dash = edition.current().dash
    return text if dash == EM_DASH else text.replace(EM_DASH, dash)


# --- citations ----------------------------------------------------------------


def join_citation(*parts: str) -> str:
    """``lab<separator>section``: the parts that are there, joined."""
    return edition.current().citation_separator.join(p for p in parts if p)


def _read_separators() -> tuple:
    """What may join a citation that is being read: this edition's
    separator, and the em dash every citation was joined with before an
    edition had a separator of its own. A bank or an exam.json written then
    still has to find its lab. The default edition's is the em dash, so it
    reads exactly what it always read."""
    own = edition.current().citation_separator
    return (own,) if own == EM_DASH else (own, EM_DASH)


def split_citation(citation: str) -> list[str]:
    """The parts ``join_citation`` joined, in order, without the empty ones."""
    own, *older = _read_separators()
    text = citation or ""
    for separator in older:
        text = text.replace(separator, own)
    return [p.strip() for p in text.split(own) if p.strip()]


def citation_starts_with(citation: str, first: str) -> bool:
    """Whether ``citation`` is ``first`` followed by more parts."""
    return any((citation or "").startswith(first + separator) for separator in _read_separators())


def citation_in_course(course: str, citation: str) -> str:
    """``course title: citation``, as a course's exam.json states a source."""
    return f"{course}{COURSE_SEPARATOR}{citation}"


def citation_without_course(citation: str) -> str:
    """The citation less the course title ``citation_in_course`` put first."""
    text = (citation or "").strip()
    return text.split(COURSE_SEPARATOR, 1)[1] if COURSE_SEPARATOR in text else text


# --- course levels ------------------------------------------------------------


def level_name(number: int, fallback: str = "") -> str:
    """What this edition calls level ``number`` (1, 2, 3 ...)."""
    names = edition.current().level_names
    return names[number - 1] if 1 <= number <= len(names) else fallback


# --- the product's documentation ----------------------------------------------


def no_docs_server() -> str:
    """Said when the product has no documentation server at all."""
    return f"{edition.current().product} has no documentation server to search yet."


def docs_off_reason(enabled: bool, url: str) -> str:
    """Why the product's documentation is not searched, or "" when it is.

    An edition with no documentation server and no address in Settings is
    simply off, and says so. It never falls back to another product's site.
    """
    ed = edition.current()
    if not (url or "").strip() and not ed.docs_url:
        return no_docs_server()
    if not enabled:
        return f"The {ed.product} docs connection is off in Settings."
    return ""
