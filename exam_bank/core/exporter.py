"""Export questions to multiple formats: CSV, QTI 2.1, Moodle XML, PDF, JSON, DOCX."""

import csv
import io
import hashlib
import json
import random
from pathlib import Path
from typing import List
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom.minidom import parseString

try:
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

from .bank import Question
from .inline_format import (
    blocks, fill_element, runs, to_html, to_html_paragraphs, to_plain, to_plain_blocks,
)
from .stem_text import question_only
from .words import citation_in_course, dashed


def export_csv(questions: List[Question], path: Path):
    """Export questions to CSV format."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "ID", "Scenario", "Stem", "Question Type", "Key", "Keys",
            "Key Source Text",
            "Distractor 1", "Distractor 2", "Distractor 3", "Distractor 4",
            "Explanation", "Topic", "Difficulty", "Bloom Level",
            "Certification ID", "Status", "Reject Reason",
            "Created By", "Assigned SME",
            "Source File", "Source Slides", "Key Source Slide",
            "Created At", "Reviewed At", "Approved At", "Tags",
            "Option Order",
        ])
        for q in questions:
            d = q.distractors + [""] * 4  # pad to at least 4
            writer.writerow([
                q.id, q.scenario, q.stem, q.question_type,
                q.key, "|".join(q.keys) if q.keys else "",
                q.key_source_text,
                d[0], d[1], d[2], d[3],
                q.explanation, q.topic, q.difficulty,
                q.bloom_level, q.certification_id, q.status,
                q.reject_reason,
                q.created_by, q.assigned_sme,
                q.source_file,
                "; ".join(str(s + 1) for s in q.source_slides),
                q.key_source_slide + 1,
                q.created_at, q.reviewed_at, q.approved_at,
                "; ".join(q.tags),
                "|".join(q.option_order) if q.option_order else "",
            ])


def export_json(questions: List[Question], path: Path):
    """Export questions to JSON format."""
    data = []
    for q in questions:
        data.append({
            "id": q.id,
            "scenario": q.scenario,
            "stem": q.stem,
            "key": q.key,
            "key_source_text": q.key_source_text,
            "distractors": q.distractors,
            "explanation": q.explanation,
            "topic": q.topic,
            "difficulty": q.difficulty,
            "bloom_level": q.bloom_level,
            "certification_id": q.certification_id,
            "status": q.status,
            "created_by": q.created_by,
            "assigned_sme": q.assigned_sme,
            "source_file": q.source_file,
            "source_slides": q.source_slides,
            "key_source_slide": q.key_source_slide,
            "tags": q.tags,
            "created_at": q.created_at,
            "reviewed_at": q.reviewed_at,
            "approved_at": q.approved_at,
        })
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")



def stable_option_order(question_id: str, count: int) -> list[int]:
    """A permutation of ``range(count)`` that depends only on the id.

    Deterministic on purpose. A question with no authored option order gets
    its key first, because ``all_choices`` is correct answers followed by
    distractors - which is how the live courses ended up 94% answerable with
    "A" in `pdi-2hr-lab`. Permuting fixes that, but permuting RANDOMLY would
    reshuffle every option of every question on every publish: an unreadable
    diff, and a plan that claims the whole pool changed when nothing did.

    Seeding from the id means the same question always lands the same way, so
    publishing twice writes the same bytes, while different questions scatter
    their keys across the positions.

    This is belt and braces: the Content Manager now shuffles options per
    attempt at render time, so a learner never sees the stored order. What
    this fixes is the file itself, and anything else that reads it.
    """
    rng = random.Random(hashlib.sha256(question_id.encode("utf-8")).hexdigest())
    idx = list(range(count))
    rng.shuffle(idx)
    return idx

def pcm_exam_items(
    questions: List[Question], *, source_label: str = ""
) -> List[dict]:
    """The ``questions`` array of a PCM ``exam.json``, and nothing else.

    Separated from :func:`export_pcm_exam_json` because there are two callers
    with different jobs. The exporter builds a whole document for download;
    publishing back replaces this one key inside the course's existing file
    and must not touch the settings around it. Shaping a question is the part
    they genuinely share, and shaped twice it would be shaped differently the
    first time either changed.

    PCM's renderer expects each question as ``{ prompt, options[],
    correct | correctIndices, ... }``. Single-select emits ``correct`` (one
    index); multi-select emits ``correctIndices`` (graded all-or-nothing).

    ``prompt`` is the question only. PCM adds its own "(Choose N)" from the
    answer count, so a count left in the stem would be shown twice - see
    :mod:`.stem_text`.
    """
    # Honour the pool's authored order. The bank returns questions
    # newest-first, so writing them in that order would reshuffle the whole
    # array on every publish — an unreadable diff, and in a pool that draws N
    # questions with shuffle off it silently changes which ones get asked.
    #
    # Questions with a place go in that order; any without one (pool_order
    # -1) follow, in the caller's order. Until 1.7.1 this sorted only when
    # EVERY question had a place, so one generated question switched the
    # course order off for the whole pool. Filing now gives a question filed
    # under a course its place (core/course_filing); this is what keeps a
    # question that somehow has none from costing the rest theirs.
    questions = sorted(
        questions,
        key=lambda q: (0, q.pool_order) if getattr(q, "pool_order", -1) >= 0 else (1, 0),
    )

    items = []
    for q in questions:
        options = list(q.all_choices)

        # A question the bank authored has no recorded option order, so
        # `all_choices` hands back the key first. Scatter it, deterministically
        # - see stable_option_order. A question ADOPTED from a course keeps the
        # order its author wrote: that is their decision, and rewriting it
        # would churn the file for no gain.
        if not getattr(q, "option_order", None) and len(options) > 1:
            options = [options[i] for i in stable_option_order(q.id, len(options))]

        def _idx_of(text: str) -> int:
            # Index of a choice in `options`; append if somehow missing
            # (e.g. a key not present in option_order) rather than fail.
            try:
                return options.index(text)
            except ValueError:
                options.append(text)
                return len(options) - 1

        correct_idx = [_idx_of(t) for t in q.correct_answers]

        # Keys in the order the course files write them - id, module, bloom,
        # scenario, prompt, options, the answer, explanation, source - which
        # is the order every course's exam.json uses. Until 1.7.2 this wrote
        # prompt and options second, so publishing reordered every question
        # in the file: the first publish from the bank (pdi-2hr-lab, course
        # 0.1.12) changed 433 lines for a handful of real edits.
        item = {"id": q.id}
        if q.topic:
            item["module"] = q.topic
        # The Bloom level, as the course files state it. The Content Manager
        # does not read it, but the course file is where a question's level is
        # recorded, the Exam Bank adopts it from there, and the sync compares
        # it. Until 1.7.2 it was not written, so that same publish stripped
        # all 30 levels from the course, and every question then showed as
        # Changed.
        if q.bloom_level:
            item["bloom"] = q.bloom_level
        if q.scenario:
            item["scenario"] = q.scenario
        item["prompt"] = question_only(q.stem)
        item["options"] = options
        if q.question_type == "multi" or len(correct_idx) > 1:
            item["correctIndices"] = sorted(set(correct_idx))
        else:
            item["correct"] = correct_idx[0] if correct_idx else 0
        if q.explanation:
            item["explanation"] = q.explanation
        # Citation for the results review — a concise "where to look" location,
        # not the answer-bearing source text. Prefer course + section.
        # A question imported from a PCM exam.json already carries the
        # citation its author wrote ("Lab 1 — Your First Win"), held in
        # source_file. Rebuilding it from `topic` would silently downgrade
        # it to the bare module name, so an authored citation wins and the
        # round-trip stays lossless. Generated questions (no authored
        # citation) still get one built from course + section.
        authored = q.source_file.strip() if q.source_type == "pcm" else ""
        cite = (q.topic or "").strip()
        if authored:
            item["source"] = authored
        elif source_label and cite:
            item["source"] = citation_in_course(source_label, cite)
        elif cite:
            item["source"] = cite
        elif q.source_file:
            item["source"] = q.source_file
        items.append(item)

    return items


def export_pcm_exam_json(
    questions: List[Question],
    path: Path,
    *,
    title: str = "Practitioner Exam",
    pass_mark: int = 80,
    questions_per_attempt: int = None,
    shuffle: bool = True,
    description: str = "",
    webhook_url: str = "",
    webhook_secret: str = "",
    source_label: str = "",
):
    """Export questions as a complete Content Manager ``exam.json``.

    A whole document, for the author to download and place. It carries only
    the settings named here, so it is **not** how an existing course gets
    updated — anything the Content Editor owns that has no parameter above
    would be dropped. See :mod:`exam_bank.core.publisher` for the in-place
    merge that a live course needs.

    ``description``, ``webhook_url``/``webhook_secret``, ``pass_mark`` and
    ``questions_per_attempt`` let the caller carry over a course's existing
    exam settings so regenerating questions doesn't wipe them.
    """
    items = pcm_exam_items(questions, source_label=source_label)

    # Field order mirrors a hand-authored exam.json for readable diffs.
    exam = {"title": title}
    if description:
        exam["description"] = description
    exam["passMark"] = pass_mark
    if questions_per_attempt:
        exam["questionsPerAttempt"] = questions_per_attempt
    exam["shuffle"] = bool(shuffle)
    exam["webhookUrl"] = webhook_url
    if webhook_secret:
        exam["webhookSecret"] = webhook_secret
    exam["questions"] = items
    path.write_text(json.dumps(exam, indent=2, ensure_ascii=False), encoding="utf-8")


def export_qti21(questions: List[Question], path: Path):
    """Export questions to IMS QTI 2.1 XML format (industry standard for LMS import)."""
    root = Element("assessmentTest", {
        "xmlns": "http://www.imsglobal.org/xsd/imsqti_v2p1",
        "identifier": "exam_bank_export",
        "title": "Exam Bank Export",
    })

    test_part = SubElement(root, "testPart", {
        "identifier": "testPart1",
        "navigationMode": "nonlinear",
        "submissionMode": "individual",
    })
    section = SubElement(test_part, "assessmentSection", {
        "identifier": "section1",
        "title": "Questions",
        "visible": "true",
    })

    for q in questions:
        item = SubElement(section, "assessmentItem", {
            "identifier": q.id,
            "title": to_plain(q.stem)[:60],
            "adaptive": "false",
            "timeDependent": "false",
        })

        # Response declaration
        resp_decl = SubElement(item, "responseDeclaration", {
            "identifier": "RESPONSE",
            "cardinality": "single",
            "baseType": "identifier",
        })
        correct_value = SubElement(resp_decl, "correctResponse")
        SubElement(correct_value, "value").text = "choice_key"

        # Item body
        item_body = SubElement(item, "itemBody")

        if q.scenario:
            scenario_p = SubElement(item_body, "p")
            fill_element(scenario_p, q.scenario)

        choice_interaction = SubElement(item_body, "choiceInteraction", {
            "responseIdentifier": "RESPONSE",
            "shuffle": "true",
            "maxChoices": "1",
        })
        fill_element(SubElement(choice_interaction, "prompt"), q.stem)

        # Key
        key_choice = SubElement(choice_interaction, "simpleChoice", {
            "identifier": "choice_key",
        })
        fill_element(key_choice, q.key)

        # Distractors
        for i, d in enumerate(q.distractors):
            dist_choice = SubElement(choice_interaction, "simpleChoice", {
                "identifier": f"choice_d{i + 1}",
            })
            fill_element(dist_choice, d)

        # Response processing
        resp_proc = SubElement(item, "responseProcessing", {
            "template": "http://www.imsglobal.org/question/qti_v2p1/rptemplates/match_correct",
        })

    # Pretty print
    xml_str = tostring(root, encoding="unicode")
    dom = parseString(xml_str)
    path.write_text(dom.toprettyxml(indent="  "), encoding="utf-8")


def export_moodle_xml(questions: List[Question], path: Path):
    """Export questions to Moodle XML format."""
    root = Element("quiz")

    for q in questions:
        question_el = SubElement(root, "question", {"type": "multichoice"})

        # Name
        name_el = SubElement(question_el, "name")
        SubElement(name_el, "text").text = to_plain(q.stem)[:80]

        # Question text (scenario + stem)
        qt = SubElement(question_el, "questiontext", {"format": "html"})
        body = ""
        if q.scenario:
            body += f"<p><em>{to_html(q.scenario)}</em></p>"
        body += f"<p>{to_html(q.stem)}</p>"
        SubElement(qt, "text").text = body

        # General feedback (explanation)
        if q.explanation:
            fb = SubElement(question_el, "generalfeedback", {"format": "html"})
            # One <p> per paragraph: explanations are written as paragraphs.
            SubElement(fb, "text").text = to_html_paragraphs(q.explanation)

        SubElement(question_el, "defaultgrade").text = "1"
        SubElement(question_el, "penalty").text = "0.3333333"
        SubElement(question_el, "single").text = "true"
        SubElement(question_el, "shuffleanswers").text = "true"

        # Correct answer
        ans_key = SubElement(question_el, "answer", {"fraction": "100", "format": "html"})
        SubElement(ans_key, "text").text = to_html(q.key)

        # Distractors
        for d in q.distractors:
            ans_d = SubElement(question_el, "answer", {"fraction": "0", "format": "html"})
            SubElement(ans_d, "text").text = to_html(d)

        # Tags
        if q.topic:
            tags_el = SubElement(question_el, "tags")
            tag_el = SubElement(tags_el, "tag")
            SubElement(tag_el, "text").text = q.topic

    xml_str = tostring(root, encoding="unicode")
    dom = parseString(xml_str)
    path.write_text(dom.toprettyxml(indent="  "), encoding="utf-8")


def export_text(questions: List[Question], path: Path, include_answers: bool = True):
    """Export questions as a formatted text document."""
    lines = ["EXAM BANK EXPORT", "=" * 60, ""]

    for i, q in enumerate(questions, 1):
        lines.append(f"Question {i}")
        lines.append("-" * 40)
        if q.topic:
            lines.append(f"Topic: {q.topic}")
        lines.append(f"Difficulty: {q.difficulty} | Bloom: {q.bloom_level}")
        lines.append("")

        if q.scenario:
            lines.append(f"Scenario: {to_plain(q.scenario)}")
            lines.append("")

        lines.append(to_plain(q.stem))
        lines.append("")

        # Shuffle choices for display
        choices = list(enumerate(["key"] + [f"d{j}" for j in range(len(q.distractors))]))
        answers = [q.key] + q.distractors
        indices = list(range(len(answers)))
        random.shuffle(indices)

        key_letter = ""
        for letter_idx, answer_idx in enumerate(indices):
            letter = chr(65 + letter_idx)  # A, B, C, D
            lines.append(f"  {letter}) {to_plain(answers[answer_idx])}")
            if answer_idx == 0:
                key_letter = letter
        lines.append("")

        if include_answers:
            lines.append(f"Correct Answer: {key_letter}")
            if q.explanation:
                lines.append(f"Explanation: {to_plain_blocks(q.explanation)}")
        lines.append("")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def _add_formatted(para, text, bold=False, italic=False, color=None, literal=False):
    """Write question text into a Word paragraph as styled runs: **bold**,
    *italic* and `code` (Consolas) on top of the paragraph's own style."""
    pieces = [(text or "", False, False, False)] if literal else runs(text)
    for chunk, b, i, code in pieces:
        run = para.add_run(chunk)
        run.bold = bold or b
        run.italic = italic or i
        if code:
            run.font.name = "Consolas"
        if color is not None:
            run.font.color.rgb = color


def _add_explanation(doc, first_para, text):
    """An explanation as Word paragraphs: the first continues the labelled
    paragraph, each later one is its own, and a code block (1.16.0) is a
    Consolas paragraph with its lines kept, never parsed for markers."""
    para = first_para
    for n, (kind, body, _lang) in enumerate(blocks(text)):
        if n:
            para = doc.add_paragraph()
        if kind == "code":
            for k, line in enumerate(body.split("\n")):
                run = para.add_run(line)
                run.font.name = "Consolas"
                if k < len(body.split("\n")) - 1:
                    run.add_break()
        else:
            _add_formatted(para, body)


def export_docx(questions: List[Question], path: Path):
    """Export questions to a formatted Word (.docx) document.

    Requires the python-docx package (``pip install python-docx``).
    Raises ImportError with a helpful message when the package is missing.
    """
    if not HAS_DOCX:
        raise ImportError(
            "python-docx is required for DOCX export. "
            "Install it with: pip install python-docx"
        )

    doc = Document()

    # -- Title --
    title = doc.add_heading("Exam Bank Export", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for i, q in enumerate(questions, 1):
        # -- Question number and format label --
        heading_text = dashed(f"Question {i}  —  ") + q.format_label
        doc.add_heading(heading_text, level=2)

        # -- Metadata line: Topic, Difficulty, Bloom's --
        meta_parts = []
        if q.topic:
            meta_parts.append(f"Topic: {q.topic}")
        meta_parts.append(f"Difficulty: {q.difficulty}")
        meta_parts.append(f"Bloom's Level: {q.bloom_level}")
        meta_para = doc.add_paragraph()
        meta_run = meta_para.add_run("  |  ".join(meta_parts))
        meta_run.font.size = Pt(10)
        meta_run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

        # -- Scenario (italic) --
        if q.scenario:
            scenario_para = doc.add_paragraph()
            _add_formatted(scenario_para, q.scenario, italic=True)

        # -- Stem (bold) --
        stem_para = doc.add_paragraph()
        _add_formatted(stem_para, q.stem, bold=True)

        # -- Build labelled choices --
        correct_set = set(q.correct_answers)
        all_answers = [q.key] + q.distractors if q.question_type == "single" else list(q.keys) + q.distractors
        # Key first, every question, so the document read "the answer is A"
        # all the way down. The PDF paper and the text export both already
        # shuffled; this one did not. Same deterministic permutation the
        # publish path uses, so a question sits the same way wherever it is
        # written out.
        if len(all_answers) > 1:
            all_answers = [all_answers[i] for i in stable_option_order(q.id, len(all_answers))]
        labels = [chr(65 + idx) for idx in range(len(all_answers))]  # A, B, C, D, ...

        for label, answer in zip(labels, all_answers):
            choice_para = doc.add_paragraph(style="List Bullet")
            correct = answer in correct_set
            green = RGBColor(0x00, 0x80, 0x00) if correct else None
            _add_formatted(choice_para, f"{label}: ", bold=correct, color=green, literal=True)
            _add_formatted(choice_para, answer, bold=correct, color=green)

        # -- Explanation --
        if q.explanation:
            doc.add_paragraph()
            exp_para = doc.add_paragraph()
            exp_label = exp_para.add_run("Explanation: ")
            exp_label.bold = True
            _add_explanation(doc, exp_para, q.explanation)

        # -- Horizontal rule between questions (skip after last) --
        if i < len(questions):
            hr_para = doc.add_paragraph()
            hr_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            hr_run = hr_para.add_run("_" * 72)
            hr_run.font.size = Pt(8)
            hr_run.font.color.rgb = RGBColor(0xAA, 0xAA, 0xAA)

    doc.save(str(path))


#: Every export format: name -> (writer, file extension, media type, label).
#: The Bank's Export, auto-export and Settings all read this one table.
FORMATS = {
    "csv": (export_csv, "csv", "text/csv", "CSV"),
    "json": (export_json, "json", "application/json", "JSON"),
    "qti": (export_qti21, "xml", "application/xml", "QTI 2.1"),
    "moodle": (export_moodle_xml, "xml", "application/xml", "Moodle XML"),
    "text": (export_text, "txt", "text/plain", "Plain text"),
    "docx": (
        export_docx, "docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "Word (.docx)",
    ),
}
