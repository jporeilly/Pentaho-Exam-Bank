/**
 * Replace a question that is too like another in its exam with a NEW one.
 *
 * Opened from the red "Replace" pill in the Report's Nearest column. The
 * server writes a completely new question for the same slot (same course
 * section, Bloom level, difficulty and shape) and scores it against the whole
 * exam, the old question included; it tries again on its own when the new one
 * comes back too close. Nothing is saved until "Accept"; the accepted question
 * goes to SME review like any other new question.
 */
import { useCallback, useEffect, useState } from "react";

import { api, ApiError, type AiReplacement, type Question, type ReportItem } from "./api";
import { Formatted } from "./inlineFormat";

function QuestionBody({ q }: { q: Question }) {
  const keys = q.question_type === "multi" ? q.keys : [q.key];
  return (
    <div className="replace-q">
      {q.scenario && (
        <p className="scenario">
          <Formatted text={q.scenario} />
        </p>
      )}
      <p className="stem">
        <Formatted text={q.stem} />
      </p>
      <ul className="replace-opts">
        {keys.filter(Boolean).map((k) => (
          <li key={"k" + k} className="opt correct">
            <Formatted text={k} />
          </li>
        ))}
        {q.distractors.map((d) => (
          <li key={"d" + d} className="opt">
            <Formatted text={d} />
          </li>
        ))}
      </ul>
      {q.explanation && (
        <p className="faint replace-why">
          <Formatted text={q.explanation} />
        </p>
      )}
    </div>
  );
}

function Score({ label, score, at }: { label: string; score: number; at: number }) {
  return (
    <span className={"replace-score" + (score >= at ? " high" : "")}>
      {label} <b>{score}%</b>
    </span>
  );
}

export function ReplaceDialog({
  item,
  onClose,
  onReplaced,
}: {
  item: ReportItem;
  onClose: () => void;
  onReplaced: () => void;
}) {
  const [proposal, setProposal] = useState<AiReplacement | null>(null);
  const [busy, setBusy] = useState<"" | "writing" | "saving">("writing");
  const [error, setError] = useState("");

  const write = useCallback(() => {
    setBusy("writing");
    setError("");
    setProposal(null);
    api
      .aiReplace(item.id)
      .then(setProposal)
      .catch((e: unknown) => setError(e instanceof ApiError ? e.message : String(e)))
      .finally(() => setBusy(""));
  }, [item.id]);
  useEffect(write, [write]);

  const accept = () => {
    if (!proposal) return;
    setBusy("saving");
    setError("");
    api
      .acceptReplacement(item.id, proposal)
      .then(() => onReplaced())
      .catch((e: unknown) => {
        setError(e instanceof ApiError ? e.message : String(e));
        setBusy("");
      });
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && busy !== "saving") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [busy, onClose]);

  const p = proposal;
  return (
    <div className="replace-backdrop" onClick={() => busy !== "saving" && onClose()}>
      <div
        className="replace-dialog card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="replace-title"
        onClick={(e) => e.stopPropagation()}
      >
        <h3 id="replace-title">
          Replace <span className="mono">{item.id}</span> with a new question
        </h3>
        <p className="faint">
          {item.nearest
            ? `It is ${item.nearest.score}% like ${item.nearest.id}. `
            : ""}
          The new question tests a different fact from the same course section, at the same level,
          and goes to SME review when you accept it.
        </p>

        {error && <div className="banner">{error}</div>}

        <div className="replace-cols">
          <section>
            <h4>Now</h4>
            {p ? (
              <QuestionBody q={p.original} />
            ) : (
              <p className="stem">
                <Formatted text={item.stem} />
              </p>
            )}
            {p?.before && (
              <p className="faint replace-near">
                {p.before.score}% like <span className="mono">{p.before.id}</span>: &ldquo;
                <Formatted text={p.before.stem} />
                &rdquo;
              </p>
            )}
          </section>
          <section>
            <h4>New</h4>
            {busy === "writing" && (
              <p className="empty" aria-live="polite">
                Writing a new question… this takes up to a minute.
              </p>
            )}
            {p && (
              <>
                <div className="replace-scores">
                  <Score label="Like the old one" score={p.likeOld} at={p.replaceAt} />
                  {p.nearest && (
                    <Score
                      label={`Nearest in the exam (${p.nearest.id})`}
                      score={p.nearest.score}
                      at={p.replaceAt}
                    />
                  )}
                  {p.attempts > 1 && (
                    <span className="faint">{p.attempts} attempts</span>
                  )}
                </div>
                {!p.distinct && (
                  <div className="banner warn">
                    Every attempt stayed at {p.replaceAt}% or more like an existing question. This
                    is the least alike; write another, or edit it by hand after accepting.
                  </div>
                )}
                <QuestionBody q={p.proposed} />
                {p.problems.length > 0 && (
                  <ul className="replace-problems">
                    {p.problems.map((x) => (
                      <li key={x.field + x.message}>{x.message}</li>
                    ))}
                  </ul>
                )}
                {p.groundedOn && <p className="faint">Written from: {p.groundedOn}</p>}
              </>
            )}
          </section>
        </div>

        <div className="toolbar replace-actions">
          <span className="grow" />
          <button className="secondary" onClick={onClose} disabled={busy === "saving"}>
            Cancel
          </button>
          <button className="secondary" onClick={write} disabled={busy !== ""}>
            Write another
          </button>
          <button onClick={accept} disabled={!p || busy !== ""}>
            {busy === "saving" ? "Saving…" : "Accept & send to review"}
          </button>
        </div>
      </div>
    </div>
  );
}

/** Whether the report offers to replace this question. */
export function offersReplace(item: ReportItem, replaceAt: number | undefined): boolean {
  return (
    replaceAt != null &&
    !!item.nearest &&
    item.nearest.score >= replaceAt &&
    item.status !== "rejected" &&
    item.status !== "retired"
  );
}
