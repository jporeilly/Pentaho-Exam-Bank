/**
 * A course accreditation issued by hand.
 *
 * The Content Manager prints one from a passed exam attempt. Someone who
 * finished a course outside the app has no attempt, so this builds the
 * attempt the Content Manager would have had - passed, named, dated - and
 * hands it to the Content Manager's own `buildCertificate`. Everything the
 * document asserts and where it sits is that code's, vendored verbatim under
 * ./vendor/pcm, so a hand-issued accreditation is the same document a learner
 * downloads.
 *
 * What is NOT on the attempt: an email and a score. The PDF never prints
 * either, and leaving them out here means there is nothing to leak if that
 * ever changed upstream.
 */
import type { AccreditingCourse } from "./api";
import { buildCertificate, type CertificateFields } from "./vendor/pcm/components/certificate";
import { credentialFor } from "./vendor/pcm/components/credential";
import type { ExamAttempt } from "./vendor/pcm/content/types";

export interface ManualIssue {
  name: string;
  organisation: string;
  /** The issue date as an <input type="date"> gives it: YYYY-MM-DD. */
  issuedOn: string;
}

/** FNV-1a, as 8 hex digits. Not security: a short, stable reference. */
function shortHash(text: string): string {
  let h = 0x811c9dc5;
  for (const ch of text) {
    h ^= ch.codePointAt(0)!;
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h.toString(16).padStart(8, "0");
}

/**
 * The reference printed at the foot, in place of an exam attempt id.
 *
 * `M-` marks it as issued by hand, so nobody goes looking for it in the
 * results sheet. Derived from what is printed rather than random: issuing the
 * same accreditation twice gives the same reference, and the preview and the
 * PDF agree without the reference having to be stored anywhere.
 */
export function manualReference(slug: string, issue: ManualIssue): string {
  const day = issue.issuedOn.replace(/-/g, "");
  const key = [slug, issue.name.trim().toLowerCase(), issue.organisation.trim().toLowerCase(), issue.issuedOn].join("|");
  return `M-${day}-${shortHash(key).toUpperCase()}`;
}

/** YYYY-MM-DD as a local date at noon: midnight would print the day before
 *  anywhere west of UTC once a timezone got involved. */
function isValidDay(day: string): boolean {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day);
  if (!m) return false;
  const d = new Date(`${day}T12:00:00`);
  // A date that does not exist (31 February) rolls over rather than failing.
  return d.getFullYear() === +m[1] && d.getMonth() + 1 === +m[2] && d.getDate() === +m[3];
}

/**
 * Everything the accreditation asserts, or null when it cannot be issued:
 * no recipient name, or no usable issue date.
 */
export function buildManualAccreditation(
  course: AccreditingCourse,
  issue: ManualIssue,
): CertificateFields | null {
  const name = issue.name.trim();
  if (!name || !isValidDay(issue.issuedOn)) return null;
  const attempt: ExamAttempt = {
    attemptId: manualReference(course.slug, issue),
    candidateId: "",
    courseId: course.slug,
    candidate: {
      name,
      email: "",
      ...(issue.organisation.trim() ? { company: issue.organisation.trim() } : {}),
    },
    score: 0,
    total: 0,
    percentage: 0,
    passed: true,
    submittedAt: `${issue.issuedOn}T12:00:00`,
  };
  return buildCertificate(
    attempt,
    course.certificate,
    course.title,
    credentialFor(course.level ?? undefined),
  );
}

/** Today in the local calendar, as YYYY-MM-DD. */
export function today(now: Date = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}
