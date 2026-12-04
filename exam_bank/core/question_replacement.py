"""Replace a question that is too like another with a NEW question.

The report scores every question against its nearest neighbour in the same
exam (similarity.py). At or above ``similarity.REPLACE_AT`` the two waste a
slot in the pool and, drawn into one paper, give each other away. A reworded
copy would not fix that: the owner asked for "completely new question as you
dont want the same question just rephrased" (2026-12-04). So this writes a
fresh one from the same course section, at the same Bloom level, difficulty
and shape, then measures it against the whole exam - the question it
replaces included - and tries again when it comes back too close.

It writes nothing. The caller shows the proposal; accepting it is a save,
and the saved question goes to SME review like any other new question.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Callable, Optional, Sequence

from .bank import Question
from .similarity import REPLACE_AT, _pct, nearest_to, needs_replacing, scores_against
from .source import SlideInfo

#: Model calls before giving up and returning the closest-to-distinct attempt.
MAX_ATTEMPTS = 3
#: Existing questions named in the prompt as ones not to repeat. Every
#: question in a course exam fits (the largest holds under 80); the cap only
#: keeps a pathological pool from crowding out the course text.
MAX_AVOID = 120

#: The fields a replacement takes from the newly written question. Everything
#: else - id, certification, topic, difficulty, Bloom level, place in the
#: pool, status and history - stays the old question's: it is the same slot
#: in the same exam with new content.
CONTENT_FIELDS = (
    "scenario", "stem", "question_type", "key", "keys", "key_source_text",
    "distractors", "option_order", "explanation", "tags",
)


@dataclass
class Replacement:
    proposed: Question
    #: The proposal's nearest neighbour among the exam's other questions.
    nearest: Optional[dict]
    #: How like the question it replaces the proposal is, as a percentage.
    like_old: int
    attempts: int
    #: False when every attempt stayed at or above REPLACE_AT.
    distinct: bool
    tried: list[dict] = field(default_factory=list)


def _one_line(text: str, limit: int = 160) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def instructions(old: Question, others: Sequence[Question], too_close: list[str]) -> str:
    """What the model is told about the questions it must not repeat."""
    lines = [
        "Write ONE completely new exam question. It REPLACES the question below, "
        "which is too similar to another question in the same exam. Do not reword "
        "it: test a different fact, decision or skill from this material, with a "
        "different scenario, a different question and a different correct answer.",
        "",
        "The question being replaced (do not repeat it):",
        f"- {_one_line((old.scenario or '') + ' ' + (old.stem or ''))} "
        f"Answer: {_one_line(old.key or '; '.join(old.keys or []), 80)}",
        "",
        "The exam already asks these; the new question must not overlap any of them:",
    ]
    for q in list(others)[:MAX_AVOID]:
        lines.append(f"- {_one_line(q.stem)}")
    if too_close:
        lines += ["", "Earlier attempts were still too close to an existing question. "
                      "Avoid these too:"]
        lines += [f"- {_one_line(s)}" for s in too_close]
    return "\n".join(lines)


def replace_question(
    old: Question,
    exam: Sequence[Question],
    source_text: str,
    *,
    generate: Callable[..., list[Question]],
    model: str,
    base_url: str,
    source_title: str = "",
    max_attempts: int = MAX_ATTEMPTS,
) -> Optional[Replacement]:
    """Write a new question for ``old``'s slot, or None if the model wrote none.

    ``exam`` is every question in ``old``'s exam (``old`` among them or not).
    ``generate`` is ``question_generation.generate_questions``, passed in so the
    tests need no model.
    """
    others = [q for q in exam if q.id != old.id]
    slide = SlideInfo(index=0, speaker_notes=source_text, title=source_title or old.topic,
                      module=old.topic or "", group=old.source_file or "")
    multi = old.question_type == "multi"
    num_keys = max(1, len(old.keys or [])) if multi else 1
    num_distractors = max(1, len(old.distractors or []))

    best: Optional[Replacement] = None
    tried: list[dict] = []
    too_close: list[str] = []
    for attempt in range(1, max_attempts + 1):
        made = generate(
            slide=slide, model=model, base_url=base_url, num_questions=1,
            difficulty=old.difficulty or "Medium", bloom_level=old.bloom_level or "Apply",
            certification_id=old.certification_id, source_file=old.source_file or "",
            custom_instructions=instructions(old, others, too_close),
            num_keys=num_keys, num_distractors=num_distractors, topic=old.topic or "",
        )
        fresh = next((q for q in made or [] if (q.stem or "").strip()), None)
        if fresh is None:
            tried.append({"attempt": attempt, "error": "The model returned no usable question."})
            continue

        proposed = copy.deepcopy(old)
        for name in CONTENT_FIELDS:
            setattr(proposed, name, copy.deepcopy(getattr(fresh, name)))
        # A new question has no order of its own yet; the publisher scatters it.
        proposed.option_order = list(fresh.option_order or [])

        near = nearest_to(proposed, others)
        # Against the old question with the whole exam's weighting, so 35%
        # here means what 35% means in the report.
        like_old = _pct(scores_against(proposed, others + [old])[-1][1])
        worst = max(near["score"] if near else 0, like_old)
        tried.append({"attempt": attempt, "stem": proposed.stem,
                      "nearest": near, "likeOld": like_old})
        candidate = Replacement(proposed=proposed, nearest=near, like_old=like_old,
                                attempts=attempt, distinct=not needs_replacing(worst))
        if best is None or worst < max(best.nearest["score"] if best.nearest else 0, best.like_old):
            best = candidate
        if candidate.distinct:
            break
        too_close.append(proposed.stem)

    if best is not None:
        best.attempts = len(tried)
        best.tried = tried
    return best


__all__ = ["REPLACE_AT", "Replacement", "replace_question", "instructions", "CONTENT_FIELDS"]
