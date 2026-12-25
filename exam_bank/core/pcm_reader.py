"""Read Pentaho Content Manager (PCM) course content as a generation source.

PCM courses live on disk as ``<courses_dir>/<slug>/`` with a ``course.json``
(title/id) at the root and one directory per lab, each holding a ``guide.md``
(the lab's markdown) and an optional ``manifest.json`` (title). This module turns
a course into the same ``SlideInfo`` list the PPTX/MCP sources produce, so the
existing generator can ground questions in the course content unchanged.

Each lab's ``guide.md`` is split on ``##`` headings into sections; every section
becomes one ``SlideInfo`` whose ``speaker_notes`` is the cleaned prose (PCM
rendering markup — tab widgets, HTML buttons, ``<dfn>`` tags, image/link syntax —
is stripped so the model grounds on plain text and ``key_source_text`` matches).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List

from .. import edition as _edition
from .source import SlideInfo
from .words import join_citation


def read_course_json(path):
    """A course's JSON file (``exam.json``, ``course.json``, ``manifest.json``), parsed.

    Read as UTF-8 with or without a byte-order mark. A Windows editor can
    save one, and ``json.loads`` refuses it. Until 1.8.1 only publishing
    accepted one; every other reader - the ids already taken, the course's id
    scheme, the sync's own count, the Courses pane, the Report - caught the
    error and skipped the file without a word, so the ids in it could be
    minted again for new questions. Raises ``OSError`` or ``ValueError``, as
    reading and ``json.loads`` do; each caller keeps its own handling.
    """
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def _humanise(slug: str) -> str:
    """Turn a slug ("03-llm-integration") into a title ("Llm Integration")."""
    s = re.sub(r"^\d+[-_]*", "", slug)            # drop leading order prefix
    s = s.replace("-", " ").replace("_", " ").strip()
    return s.title() if s else slug


def list_pcm_courses(courses_dir) -> List[dict]:
    """List courses under ``courses_dir`` as ``[{"slug", "title"}]``.

    A course is any direct subdirectory containing a ``course.json``. Title
    comes from course.json ``title`` (then ``id``), else the humanised slug.
    Returns [] when the directory is missing/empty.

    Only this edition's courses are listed (``edition.owns_course``): a
    course says whose it is in its ``course.json``, and a bank that showed
    another edition's could file its questions into them. A course whose
    file cannot be read is the default edition's, as before.
    """
    root = Path(courses_dir) if courses_dir else None
    if not root or not root.is_dir():
        return []
    out: List[dict] = []
    for child in sorted(root.iterdir(), key=lambda p: p.name):
        if not child.is_dir():
            continue
        cj = child / "course.json"
        if not cj.is_file():
            continue
        title = ""
        data = None
        try:
            data = read_course_json(cj)
            if isinstance(data, dict):
                title = str(data.get("title") or data.get("id") or "").strip()
        except Exception:
            title = ""
        if not _edition.owns_course(data if isinstance(data, dict) else {}):
            continue
        out.append({"slug": child.name, "title": title or _humanise(child.name)})
    return out


def clean_markdown(md: str) -> str:
    """Strip PCM rendering markup, leaving plain prose for LLM grounding."""
    if not md:
        return ""
    # Encoded tab-widget blobs (carry a big data-tabs attribute) — drop whole.
    md = re.sub(r'<div class="pcm-tabs-widget".*?</div>', "", md, flags=re.S)
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)        # HTML comments
    md = re.sub(r"<dfn[^>]*>(.*?)</dfn>", r"\1", md, flags=re.S)  # unwrap glossary terms
    md = re.sub(r"<[^>]+>", "", md)                       # any remaining HTML tags
    md = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", md)     # images → alt text
    md = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", md)      # links → link text
    md = re.sub(r"^\s*:{3,}.*$", "", md, flags=re.M)      # ::: directive fences
    md = re.sub(r"\n{3,}", "\n\n", md)                    # collapse blank runs
    return md.strip()


def _split_sections(md: str, level: int = 2):
    """Split markdown into (heading|None, body_text) on H2 (## ) headings.

    Deeper headings stay within their section. Text before the first heading
    of that level is a leading section with heading None.

    ``level`` is the number of hashes to split on — 2 for H2, 3 for H3. A
    workshop guide often has no H2 at all, only H3s, which splitting on H2
    alone turns into one enormous section; see ``load_pcm_course``.
    """
    sections = []
    cur_head = None
    cur: List[str] = []
    pattern = re.compile(r"^#{%d}(?!#)\s+(.+?)\s*$" % level)
    for ln in md.splitlines():
        m = pattern.match(ln)
        if m:
            if cur_head is not None or any(s.strip() for s in cur):
                sections.append((cur_head, "\n".join(cur)))
            cur_head = m.group(1).strip()
            cur = []
        else:
            cur.append(ln)
    if cur_head is not None or any(s.strip() for s in cur):
        sections.append((cur_head, "\n".join(cur)))
    return sections


def list_pcm_labs(courses_dir, slug: str) -> List[dict]:
    """List a course's labs as ``[{"slug","title"}]`` (dirs with a guide.md).

    Lets the caller scope generation to a single lab/module instead of the
    whole course. Returns [] when the course has no readable labs.
    """
    course_dir = Path(courses_dir) / slug if courses_dir else None
    if not course_dir or not course_dir.is_dir():
        return []
    out: List[dict] = []
    for lab_dir in sorted(course_dir.iterdir(), key=lambda p: p.name):
        if lab_dir.is_dir() and (lab_dir / "guide.md").is_file():
            title = _lab_title(lab_dir)
            out.append({
                "slug": lab_dir.name,
                "title": title,
                # Still listed, not hidden: reading the whole course skips it,
                # but an author who picks it deliberately gets it, and a lab
                # that simply disappeared would look like a bug.
                "frontMatter": is_front_matter(title, lab_dir.name),
            })
    return out


_SUMMARY_HEADING = re.compile(r"^##\s+(\S.*?)\s*$")
_SUMMARY_LAB_LINK = re.compile(r"\]\(\s*(?:\./)?([^/)\s]+)/guide\.md")
_SUMMARY_TOPIC_PAGE = re.compile(r"<!--\s*topic-page:\s*([^\s>]+)\s*-->")


def summary_modules(courses_dir, slug: str) -> dict:
    """``{lab dir: module}`` from the course's SUMMARY.md.

    The module is the `##` heading a lab is listed under, which is what the
    courses' exams file their questions under ("See It Scale", not the lab
    "One Pipeline, Many Files"). A `###` sub-topic belongs to the `##` above
    it. A `<!-- topic-page: lab -->` marker names a lab as well. Empty when
    the course has no readable SUMMARY.md.
    """
    summary = Path(courses_dir) / slug / "SUMMARY.md" if courses_dir else None
    try:
        text = summary.read_text(encoding="utf-8") if summary else ""
    except (OSError, UnicodeDecodeError):
        return {}
    out: dict = {}
    module = ""
    for line in text.splitlines():
        m = _SUMMARY_HEADING.match(line)
        if m:
            module = m.group(1)
            continue
        if module:
            for lab in _SUMMARY_LAB_LINK.findall(line) + _SUMMARY_TOPIC_PAGE.findall(line):
                out.setdefault(lab, module)
    return out


def _lab_title(lab_dir: Path) -> str:
    mf = lab_dir / "manifest.json"
    if mf.is_file():
        try:
            data = read_course_json(mf)
            if isinstance(data, dict) and data.get("title"):
                return str(data["title"]).strip()
        except Exception:
            pass
    return _humanise(lab_dir.name)


# Drop sections whose cleaned prose is too thin to write a question from.
_MIN_SECTION_CHARS = 60


# Labs that are front matter rather than subject matter: how to use the guide,
# how to check the environment, what the course will cover. There is no
# certification question in any of it, and asking for one produces "What is the
# primary purpose of the Before You Start section?" — an exam about the
# training material.
#
# Matched against the lab's WHOLE title or slug, never as a substring of a
# section heading. "Navigating Report Designer — Welcome Screen" is a real
# Report Designer feature and a loose match would have thrown it away.
#
# "Overview" is deliberately absent. Thirteen labs are called exactly that,
# but thirty-five more are "Overview of Schemas", "Overview of MDX Query" and
# so on, which are the real thing; the bare ones would need judging
# individually rather than by name.
_FRONT_MATTER_LABS = {"before you start", "welcome"}


def is_front_matter(title: str, slug: str = "") -> bool:
    """True when a lab is course furniture rather than examinable material."""
    if (title or "").strip().lower() in _FRONT_MATTER_LABS:
        return True
    # Slugs carry an order prefix: "00-before-you-start".
    bare = re.sub(r"^\d+[-_]*", "", (slug or "").strip().lower()).replace("-", " ")
    return bare in _FRONT_MATTER_LABS


# How deep sub-splitting will go: H3, then H4. Below that the headings stop
# being sections and start being steps ("Run Python script - prompt.py"),
# which make thin, procedural questions.
_DEEPEST_SPLIT_LEVEL = 4


def _pieces(heading, body: str, max_chars: int, level: int = 3):
    """One section, or its sub-sections when it is too long for the model.

    Yields ``(heading, prose)``. Splitting happens **only** when a section
    actually overflows, so the sections across the Content Manager that
    already fit are left exactly as they were — this cannot change what the
    generator sees for material that was never a problem.

    Workshop guides are the case this exists for. Several have **no H2 at
    all** — one H1 title and then a dozen or more H3s — so splitting on H2
    alone yields a single section of 100k+ characters that the model silently
    reads the first fifth of.

    Each piece is re-checked and split deeper if it is still too long, because
    one over-long H3 inside an over-long H2 is common: a "Components" section
    is a list of components, each its own H4.

    A piece with nothing left to split on is yielded whole. Half a section is
    worse than a long one, and the caller flags what still does not fit.
    """
    prose = clean_markdown(body)
    if max_chars <= 0 or len(prose) <= max_chars:
        yield heading, prose
        return
    if level > _DEEPEST_SPLIT_LEVEL:
        yield heading, prose
        return

    subs = _split_sections(body, level=level)
    named = [(h, b) for h, b in subs if h]
    if not named:
        # No headings at this level — try the next one down before giving up.
        yield from _pieces(heading, body, max_chars, level + 1)
        return

    # Text before the first sub-heading belongs to the parent, not to a
    # sub-section, and is kept only if there is enough of it to write from.
    lead = clean_markdown(next((b for h, b in subs if h is None), ""))
    if len(lead) >= _MIN_SECTION_CHARS:
        yield heading, lead

    for sub_heading, sub_body in named:
        # Keep the parent in the title so a question's topic still says which
        # part of the course it came from.
        combined = join_citation(heading, sub_heading)
        yield from _pieces(combined, sub_body, max_chars, level + 1)


def load_pcm_course(
    courses_dir, slug: str, lab_slug: str = "", max_chars: int = 0
) -> List[SlideInfo]:
    """Read a PCM course into a list of SlideInfo (one per section).

    Lab directories (any subdir of the course containing ``guide.md``) are read
    in sorted order; each guide is split into sections and cleaned. Sections
    with too little prose are skipped. When ``lab_slug`` is given, only that one
    lab/module is read (the rest of the course is skipped).

    ``max_chars`` is how much source the model can take in one go. Give it and
    any section longer than that is split again on its H3 headings; leave it 0
    and sections are split on H2 only, as they always were. The limit is passed
    in rather than read here so that reading a course does not depend on which
    model happens to be configured — that is the caller's business.

    Front-matter labs are skipped when reading a whole course. Naming one in
    ``lab_slug`` reads it anyway: asking for that lab specifically is a clear
    instruction, and answering it with nothing would be obtuse.
    """
    course_dir = Path(courses_dir) / slug
    slides: List[SlideInfo] = []
    if not course_dir.is_dir():
        return slides
    modules = summary_modules(courses_dir, slug)
    idx = 0
    for lab_dir in sorted(course_dir.iterdir(), key=lambda p: p.name):
        if not lab_dir.is_dir():
            continue
        if lab_slug and lab_dir.name != lab_slug:
            continue
        guide = lab_dir / "guide.md"
        if not guide.is_file():
            continue
        lab_title = _lab_title(lab_dir)
        if not lab_slug and is_front_matter(lab_title, lab_dir.name):
            continue
        try:
            raw = guide.read_text(encoding="utf-8")
        except Exception:
            continue
        for heading, body in _split_sections(raw):
            for piece_heading, prose in _pieces(heading, body, max_chars):
                if len(prose) < _MIN_SECTION_CHARS:
                    continue
                title = join_citation(lab_title, piece_heading)
                # Prepend the heading so the model sees the section topic in-context.
                notes = f"{piece_heading}\n\n{prose}" if piece_heading else prose
                slides.append(SlideInfo(
                    index=idx, speaker_notes=notes, title=title, group=lab_title,
                    module=modules.get(lab_dir.name, ""),
                ))
                idx += 1
    return slides
