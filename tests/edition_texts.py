"""Every prompt a model is sent, and the edition's messages a person reads.

``collect()`` returns them by name, for the edition the process is running
as. ``tests/test_edition_words.py`` uses it twice:

- the default edition's texts are compared, byte for byte, with
  ``tests/fixtures/default_edition_texts.json``, which was written by this
  same function from the code as it was before the edition switch
  (commit 699572c), so nothing the default edition says can drift;
- every other edition's texts are searched for the words it must never use.

The model is never called: ``providers.generate`` is replaced for the length
of the collection by a recorder, and put back.

The sample question is about nothing in particular on purpose. It is part of
most prompts, so a product's word in it would be found in every edition.
"""

from __future__ import annotations

CONSTANTS = (
    "SCENARIO_AND_STEM_RULES", "EXPLANATION_RULES", "PROOFREAD_RULES", "ANSWER_RULES",
    "REWRITE_SYSTEM_PROMPT", "WRITING_RULES", "EXPLANATION_REWRITE_RULES",
    "REWRITE_CHECK_RULES", "GENERATION_SYSTEM_PROMPT",
)

SOURCE_TEXT = "Orders are loaded every night. A failed load is tried again the next morning."


def _single():
    from exam_bank.core.bank import Question
    return Question(
        id="q-1", scenario="A team loads orders every night.",
        stem="What happens to a load that fails?", question_type="single",
        key="It is tried again the next morning.",
        key_source_text="A failed load is tried again the next morning.",
        distractors=["It is dropped without a record.", "It is tried again at once.",
                     "It stops every later load."],
        explanation="A failed load is **tried again** the next morning.",
        option_order=[],
    )


def _multi():
    from exam_bank.core.bank import Question
    return Question(
        id="q-2", scenario="A team loads orders every night.",
        stem="Which two statements describe the nightly load?", question_type="multi",
        key="It runs every night.", keys=["It runs every night.", "A failed load is tried again."],
        key_source_text="Orders are loaded every night.",
        distractors=["It runs once a week.", "A failed load is dropped."],
        explanation="",
    )


def collect() -> dict[str, str]:
    from exam_bank.api.routers import chat as chat_router
    from exam_bank.core import chat as chat_core
    from exam_bank.core import generation_prompts as gp
    from exam_bank.core import providers, report
    from exam_bank.core import question_generation as qg
    from exam_bank.core import question_refinement as qr
    from exam_bank.core import writing_style
    from exam_bank.core.docs import DocSection
    from exam_bank.core.mcp_client import SearchResult
    from exam_bank.core.source import SlideInfo

    out: dict[str, str] = {}

    # --- the rules and the two system prompts ---------------------------
    for name in CONSTANTS:
        out[f"generation_prompts.{name}"] = getattr(gp, name)
    out["generation_prompts.build_prompt.plain"] = gp.build_prompt(
        SlideInfo(index=0, speaker_notes=SOURCE_TEXT))
    out["generation_prompts.build_prompt.full"] = gp.build_prompt(
        SlideInfo(index=3, speaker_notes=SOURCE_TEXT, title="Loading orders", body_text="Nightly loads."),
        num_questions=2, difficulty="Hard", bloom_level="Analyze", certification="A course",
        custom_instructions="Keep every answer short.",
        question_specs=[{"type": "single", "num_choices": 4},
                        {"type": "multi", "num_correct": 2, "num_choices": 5}],
    )
    out["question_refinement.REWRITE_INSTRUCTION"] = qr.REWRITE_INSTRUCTION
    out["question_refinement.system_prompt_for_review"] = qr.system_prompt_for_review()
    out["question_refinement.CHECK_FAILED"] = qr.CHECK_FAILED

    # --- every operation that asks a model ------------------------------
    calls: list[tuple[str, str]] = []

    def record(prompt="", model="", system="", **_kw):
        calls.append((prompt, system))
        return ""

    def asked(name: str, run) -> None:
        calls.clear()
        result = run()
        prompt, system = calls[-1]
        out[f"{name}.prompt"], out[f"{name}.system"] = prompt, system
        return result

    real = providers.generate
    providers.generate = record
    try:
        asked("improve_question.single", lambda: qr.improve_question(_single(), "m"))
        asked("improve_question.multi", lambda: qr.improve_question(_multi(), "m"))
        failed = asked("qa_check_question", lambda: qr.qa_check_question(_single(), "m"))
        out["qa_check_question.unreadable"] = failed[0]["issue"]
        asked("generate_explanation.grounded",
              lambda: qr.generate_explanation(_single(), "m", source_text=SOURCE_TEXT))
        asked("generate_explanation.ungrounded", lambda: qr.generate_explanation(_multi(), "m"))
        asked("check_rewrite.rewrite",
              lambda: qr.check_rewrite(_single(), _single(), "m", source_text=SOURCE_TEXT))
        asked("check_rewrite.question", lambda: qr.check_rewrite(None, _multi(), "m"))
        asked("ai_assign_keys", lambda: qr.ai_assign_keys(_single(), "m"))
        asked("review_answers", lambda: qr.review_answers(_multi(), "m"))
        asked("auto_fix.single",
              lambda: qg._auto_fix_question(_single(), ["A distractor repeats the answer."], "m"))
        asked("auto_fix.multi",
              lambda: qg._auto_fix_question(_multi(), ["A distractor repeats the answer."], "m"))
        asked("generate_questions",
              lambda: qg.generate_questions(SlideInfo(index=0, speaker_notes=SOURCE_TEXT), "m"))
    finally:
        providers.generate = real

    # --- AI Chat ----------------------------------------------------------
    out["chat.SYSTEM"] = chat_core.SYSTEM
    sources = chat_core.app_sources([
        DocSection(document="Publishing to a Course", heading="Publish and push",
                   text="Choose Publish.", slug="09-publishing", anchor="publish-and-push"),
    ]) + chat_core.pentaho_sources([
        SearchResult("Ports", "https://docs.example.com/ports", "The server listens on 8080."),
    ])
    out["chat.build_messages"] = chat_core.build_messages(
        [{"role": "user", "content": "And before that?"}], "Which port?", sources)[-1]["content"]

    def not_covered(app: bool, product: bool, **state) -> str:
        body = chat_router.ChatRequest(
            messages=[{"role": "user", "content": "Which port?"}], appDocs=app, pentahoDocs=product)
        host = chat_router._docs_host()
        if product and not host:
            # An edition whose product has no documentation server: the
            # search is off, which is the only way the router gets here.
            from exam_bank.core import words
            state = {"reason": words.docs_off_reason(False, "")}
        grounding = {"app": {"searched": app, "found": 0},
                     "pentaho": {"searched": False, "found": 0, "host": host, **state}}
        return chat_router._not_covered(body, grounding, host)

    out["chat.not_covered.app_only"] = not_covered(True, False)
    out["chat.not_covered.both"] = not_covered(True, True)
    out["chat.not_covered.product_only"] = not_covered(False, True)
    out["chat.not_covered.error"] = not_covered(True, True, error="No answer within 15 seconds.")
    out["chat.not_covered.error.product_only"] = not_covered(False, True, error="No answer.")
    out["chat.not_covered.off"] = not_covered(True, True, reason="The docs connection is off.")
    out["chat.not_covered.off.product_only"] = not_covered(False, True, reason="The docs connection is off.")

    # --- the writing standard's notes, and the report's level names -----
    out["writing_style.flow_notes"] = " | ".join(
        writing_style.flow_notes("Why.\n\nNo such thing \u2192 Nor this"))
    out["writing_style.text_notes"] = " | ".join(writing_style.text_notes('It reads the "orders" table.'))
    for number in (1, 2, 3):
        out[f"report.level.{number}"] = report.BARS[number]["name"]
    return out
