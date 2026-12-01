import { useEffect, useMemo, useRef, useState } from "react";

import { api, ApiError, type AccreditingCourse } from "./api";
import { buildManualAccreditation, today } from "./accreditation";
import {
  drawCertificate,
  PAGE_H,
  PAGE_W,
  renderCertificatePdf,
  type CertificateFields,
} from "./vendor/pcm/components/certificate";

/**
 * Issue a course accreditation by hand, for someone who finished a course
 * outside the Content Manager.
 *
 * The preview and the PDF are both drawn by the Content Manager's own
 * certificate code from the same fields, so what is on screen is the file
 * that downloads, and both are what a learner gets on passing.
 */
export function AccreditationPane() {
  const [courses, setCourses] = useState<AccreditingCourse[] | null>(null);
  const [error, setError] = useState("");
  const [slug, setSlug] = useState("");
  const [name, setName] = useState("");
  const [organisation, setOrganisation] = useState("");
  const [issuedOn, setIssuedOn] = useState(today());
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState("");

  useEffect(() => {
    api
      .accreditingCourses()
      .then((c) => {
        setCourses(c);
        setSlug((s) => s || c[0]?.slug || "");
      })
      .catch((e: unknown) => setError(e instanceof ApiError ? e.message : String(e)));
  }, []);

  const course = courses?.find((c) => c.slug === slug) ?? null;
  const fields = useMemo(
    () => (course ? buildManualAccreditation(course, { name, organisation, issuedOn }) : null),
    [course, name, organisation, issuedOn],
  );

  async function download() {
    if (!fields) return;
    setBusy(true);
    setError("");
    try {
      const bytes = await renderCertificatePdf(fields);
      const url = URL.createObjectURL(new Blob([bytes], { type: "application/pdf" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = fields.filename;
      link.click();
      URL.revokeObjectURL(url);
      setSaved(fields.filename);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  if (error && !courses) return <div className="banner">{error}</div>;
  if (!courses) return <div className="empty">Loading courses…</div>;
  if (courses.length === 0)
    return (
      <div className="empty">
        No course in the Content Manager awards a course accreditation (none has a
        completionCertificate block in its course.json).
      </div>
    );

  return (
    <div className="accreditation">
      <div className="card accreditation-form">
        <p className="lede">
          Issue a course accreditation by hand, for someone who completed a course outside the
          Content Manager. It is the same document a learner downloads on passing: wording,
          topics, capstone and signatory come from the course's course.json.
        </p>
        {error && <div className="banner">{error}</div>}
        <label className="field">
          <span className="field-label">Course</span>
          <select value={slug} onChange={(e) => setSlug(e.target.value)}>
            {courses.map((c) => (
              <option key={c.slug} value={c.slug}>
                {c.certificate.title?.trim() || c.title}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className="field-label">Recipient name</span>
          <input
            value={name}
            placeholder="As it should be printed"
            onChange={(e) => setName(e.target.value)}
          />
        </label>
        <label className="field">
          <span className="field-label">Organisation</span>
          <input
            value={organisation}
            placeholder="Optional, printed under the name"
            onChange={(e) => setOrganisation(e.target.value)}
          />
        </label>
        <label className="field">
          <span className="field-label">Issue date</span>
          <input type="date" value={issuedOn} onChange={(e) => setIssuedOn(e.target.value)} />
        </label>
        {course && (
          <p className="faint field-hint">
            Signed by {course.certificate.signatory?.name?.trim() || "no signatory"}
            {fields?.expiresOn ? `; valid until ${fields.expiresOn}` : "; does not expire"}.
          </p>
        )}
        <div className="toolbar accreditation-actions">
          <button onClick={download} disabled={!fields || busy}>
            {busy ? "Generating…" : "Download PDF"}
          </button>
          {!name.trim() && <span className="faint">Enter the recipient's name.</span>}
        </div>
        {saved && (
          <p className="faint">
            <code className="mono">{saved}</code> has been downloaded.
          </p>
        )}
      </div>
      <div className="card accreditation-preview">
        <span className="field-label">Preview</span>
        {fields ? (
          <Preview fields={fields} />
        ) : (
          <div className="empty">The preview appears once the recipient's name is entered.</div>
        )}
      </div>
    </div>
  );
}

/** The accreditation drawn onto a canvas, at the width the pane gives it. */
function Preview({ fields }: { fields: CertificateFields }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [width, setWidth] = useState(720);

  useEffect(() => {
    const canvas = ref.current;
    const box = canvas?.parentElement;
    if (!box || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(() => setWidth(Math.max(320, box.clientWidth)));
    observer.observe(box);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const canvas = ref.current;
    // jsdom has no 2D context; the tests check the fields, not the pixels.
    const ctx = canvas?.getContext?.("2d");
    if (!canvas || !ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const scale = (width / PAGE_W) * dpr;
    canvas.width = Math.round(PAGE_W * scale);
    canvas.height = Math.round(PAGE_H * scale);
    canvas.style.width = `${width}px`;
    canvas.style.height = `${(width * PAGE_H) / PAGE_W}px`;
    drawCertificate(ctx, fields, scale);
  }, [fields, width]);

  return (
    <div className="accreditation-canvas">
      <canvas ref={ref} aria-label={`Preview of ${fields.filename}`} role="img" />
    </div>
  );
}
