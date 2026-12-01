// Completion certificate for a passed exam.
//
// Three layers, deliberately separated:
//
//   buildCertificate   — WHAT it asserts (wording, dates, filename). Pure,
//                        so the claims a credential makes are pinned by tests.
//   layoutCertificate  — WHERE everything sits, as a list of draw ops in
//                        A4-landscape points. Renderer-agnostic.
//   renderCertificatePdf / drawCertificate
//                      — the two backends that walk those ops: jsPDF for the
//                        download, canvas for the on-screen preview.
//
// The middle layer exists so the preview and the PDF cannot drift. Laying
// the certificate out twice — once for each — would be the same decision in
// two places, and the first change to one would quietly make the preview a
// lie about the file the learner downloads.
//
// Everything printed comes from the attempt already persisted locally, so a
// learner on an offline VM gets their certificate the moment they pass — it
// never waits on the results webhook, which is queued and retried precisely
// because delivery is not guaranteed.

import type { CourseCertificate, ExamAttempt } from "../content/types";
import { CREDENTIAL_WORDS, type Credential } from "./credential";

/** Years a certificate is valid when the course doesn't say. */
export const DEFAULT_VALID_YEARS = 2;

/** A4 landscape in points — the shape a certificate is expected to be. */
export const PAGE_W = 841.89;
export const PAGE_H = 595.28;

/** Left margin. The layout is left-aligned, so this is the spine that
 *  every block hangs from. */
const M = 118;
/** Width of the full-bleed band down the left edge. */
const BAND = 26;
/** Fraction of the page diagonal the watermark should span. */
const WATERMARK_SPAN = 0.74;
/** Width of the text column. The rest of the page belongs to the seal,
 *  which is what stops the layout reading as a letter. */
const TEXT_W = 462;

const INK = "#18181b";
const MUTED = "#5a5a5f";
const RULE = "#b8b8bd";
const SIG_INK = "#1c2b4a";
const ACCENT = "#18181b";

export interface CertificateFields {
  /** What the course awards: a course accreditation, at every level
   *  since 2026-11-10 (credential.ts). Sets the heading, the seal and
   *  the statement's verb (credential.ts). */
  credential: Credential;
  /** "This confirms that <name> has been accredited in" — the run-up
   *  to the title. Split from the rest so the course name can be SET as
   *  a title rather than buried mid-sentence; read top to bottom the
   *  three parts still make one sentence. */
  lead: string;
  /** "having demonstrated proficiency in:" — or the prose skills version,
   *  or "" when the course names neither. */
  proficiency: string;
  recipient: string;
  /** The candidate's organisation from the intake form, printed under
   *  their name. Null when they left it blank — it is optional on the
   *  form, so the line is dropped rather than left as a gap.
   *
   *  Their email is deliberately NOT printed: it identifies the holder
   *  on a document they may hand to someone else, and the attempt id at
   *  the foot already ties this back to the results sheet. */
  organisation: string | null;
  courseTitle: string;
  /** Topics listed under the statement. Empty when the course gives a
   *  prose `skills` phrase instead, which folds into `statement`. */
  topics: string[];
  /** One line naming the capstone the learner delivered. Null when the
   *  course has no capstone — the line is dropped rather than printed
   *  as an empty claim. */
  capstone: string | null;
  /** Pale word set large behind the content. Null when the course does
   *  not ask for one. */
  watermark: string | null;
  /** Formatted pass date, e.g. "19 September 2026". */
  issuedOn: string;
  /** Formatted expiry, or null when the credential doesn't expire. */
  expiresOn: string | null;
  signatoryName: string | null;
  signatoryTitle: string | null;
  /** Printed small, so a certificate can be checked against the
   *  results sheet without trusting the paper.
   *
   *  The SCORE is deliberately absent from this whole type. A pass is a
   *  pass; printing the mark on a document the holder hands to an
   *  employer publishes how narrowly they got there, and certification
   *  bodies keep it between themselves and the candidate. It stays on
   *  the attempt and in the results sheet. */
  attemptId: string;
  filename: string;
}

/** 19 September 2026 — unambiguous across GB/US, unlike a numeric date. */
function formatDate(d: Date): string {
  return `${d.getDate()} ${d.toLocaleString("en-GB", { month: "long" })} ${d.getFullYear()}`;
}

/**
 * Add whole years, clamping 29 February to 28 February rather than
 * rolling into 1 March. A credential that expires on a date that does
 * not exist in the target year is a support ticket.
 */
export function addYears(date: Date, years: number): Date {
  const out = new Date(date.getTime());
  const day = out.getDate();
  out.setFullYear(out.getFullYear() + years);
  if (out.getDate() !== day) out.setDate(0);
  return out;
}

/** Filesystem-safe slug for the filename — no spaces, no punctuation. */
function slugForFile(s: string): string {
  return s
    .normalize("NFKD")
    .replace(/[^\w\s-]/g, "")
    .trim()
    .replace(/\s+/g, "-")
    // "Developer - Practitioner" would otherwise slug to
    // "developer---practitioner"; collapse runs and trim the ends.
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "")
    .toLowerCase() || "accreditation";
}

/**
 * Work out everything the certificate asserts.
 *
 * Returns null when the attempt did not pass: a certificate is issued
 * for passing, and making that a caller's responsibility invites the
 * one bug that must never happen here.
 */
export function buildCertificate(
  attempt: ExamAttempt,
  cert: CourseCertificate | undefined,
  courseTitle: string,
  credential: Credential = "accreditation",
): CertificateFields | null {
  if (!attempt.passed) return null;

  const recipient = attempt.candidate?.name?.trim() || "";
  // An unnamed recipient cannot be certified. The intake makes the name
  // required whenever `collectCandidate` is on, so this only trips for a
  // course that certifies without identifying anyone — a misconfiguration
  // worth failing on rather than printing "This certifies that  has…".
  if (!recipient) return null;

  // The certificate's own title wins: the sidebar wants the short
  // operational name, the credential the full formal one.
  const printedTitle = cert?.title?.trim() || courseTitle;
  const topics = (cert?.topics ?? []).map((t) => t.trim()).filter(Boolean);
  const skills = cert?.skills?.trim();

  const issued = new Date(attempt.submittedAt);
  const years = cert?.validYears ?? DEFAULT_VALID_YEARS;
  const expires = years > 0 ? addYears(issued, years) : null;

  // Topics win over the prose phrase: a list reads better on a page and
  // is easier to keep true as a course changes. `skills` stays supported
  // for a course that would rather say it in a sentence.
  const proficiency = topics.length > 0
    ? "having demonstrated proficiency in:"
    : skills
      ? `having demonstrated proficiency in ${skills}.`
      : "";

  const words = CREDENTIAL_WORDS[credential];
  const lead = `This confirms that ${recipient} ${words.statement}`;

  return {
    credential,
    lead,
    proficiency,
    recipient,
    organisation: attempt.candidate?.company?.trim() || null,
    capstone: cert?.capstone?.trim() || null,
    watermark: cert?.watermark?.trim() || null,
    courseTitle: printedTitle,
    topics,
    issuedOn: formatDate(issued),
    expiresOn: expires ? formatDate(expires) : null,
    signatoryName: cert?.signatory?.name?.trim() || null,
    signatoryTitle: cert?.signatory?.title?.trim() || null,
    attemptId: attempt.attemptId,
    filename: `${slugForFile(printedTitle)}-${words.file}-${slugForFile(recipient)}.pdf`,
  };
}

// ── Layout ──────────────────────────────────────────────────────────

export type Font = "serif" | "sans";
export type Weight = "normal" | "bold" | "italic";

export type Op =
  | { k: "rect"; x: number; y: number; w: number; h: number; lw: number; colour: string }
  /** Filled rectangle — the edge band and any solid block. */
  | { k: "fill"; x: number; y: number; w: number; h: number; colour: string; alpha?: number }
  /** Circle, filled or stroked — the seal. */
  | {
      k: "circle"; cx: number; cy: number; r: number; colour: string;
      style: "fill" | "stroke"; lw?: number;
    }
  | { k: "line"; x1: number; y1: number; x2: number; y2: number; lw: number; colour: string }
  | {
      k: "text"; x: number; y: number; text: string; size: number;
      font: Font; weight: Weight; colour: string; tracking?: number;
      /** 0..1. Used by the watermark, which has to sit behind the text
       *  without competing with it. */
      alpha?: number;
      /** Degrees counter-clockwise about the anchor. Positive runs the
       *  text up to the right. */
      angle?: number;
      /** When set, `x` is the CENTRE of the run, not its start. The
       *  seal's stacked lines have to share one axis. */
      centred?: boolean;
    }
  /** Cubic polybezier: `start`, then a run of [c1x,c1y,c2x,c2y,x,y]. */
  | {
      k: "path"; start: [number, number];
      curves: Array<[number, number, number, number, number, number]>;
      lw: number; colour: string;
    };

/** Text measurement, supplied by whichever backend is laying out. */
export type Measure = (text: string, size: number, font: Font, weight: Weight) => number;

/** Greedy word wrap using the backend's own metrics. */
export function wrap(
  text: string, max: number, size: number, font: Font, weight: Weight, measure: Measure,
): string[] {
  const words = text.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let line = "";
  for (const w of words) {
    const next = line ? `${line} ${w}` : w;
    if (line && measure(next, size, font, weight) > max) {
      lines.push(line);
      line = w;
    } else {
      line = next;
    }
  }
  if (line) lines.push(line);
  return lines;
}

/** One pen stroke: a start point, then a run of [c1x,c1y,c2x,c2y,x,y]. */
type Stroke = {
  start: [number, number];
  curves: Array<[number, number, number, number, number, number]>;
};

/**
 * Stand-in handwritten signatures, one per signatory, keyed by the name as
 * course.json gives it (compared case- and space-insensitively).
 *
 * Drawn as bezier strokes rather than set in a script font: it keeps the
 * certificate free of an embedded typeface and its licence, and it is
 * honest about what this is — a printed mark, not a captured autograph.
 * Coordinates live in a 0..270 × 0..62 box, scaled by the caller.
 *
 * Keyed, not shared: until 2026-12-01 there was ONE drawing, a "J. Allaway",
 * printed above whatever name course.json held, so changing the signatory to
 * Cameron Fortier would have put his name under someone else's mark. A
 * signatory with no drawing here gets the rule and the printed name only,
 * never another person's signature. Add a drawing here when the signatory
 * changes.
 */
const JASON_ALLAWAY: Stroke[] = [
  // Capital J — looped head, long stem, descender hooking left.
  {
    start: [34, 6],
    curves: [
      [46, 1, 59, 8, 53, 20],
      [48, 31, 42, 40, 35, 48],
      [29, 56, 16, 57, 9, 50],
      [5, 46, 8, 39, 13, 38],
    ],
  },
  // "ason" — rising flow with two loops.
  {
    start: [20, 44],
    curves: [
      [30, 32, 42, 27, 50, 34],
      [58, 41, 50, 49, 44, 44],
      [39, 39, 45, 31, 55, 30],
      [65, 29, 71, 38, 77, 44],
      [83, 50, 91, 46, 93, 37],
    ],
  },
  // Capital A — two strokes to a peak.
  {
    start: [101, 51],
    curves: [
      [107, 34, 113, 19, 119, 9],
      [123, 3, 128, 6, 130, 15],
      [134, 29, 138, 41, 142, 51],
    ],
  },
  // A's crossbar.
  { start: [111, 37], curves: [[119, 33, 128, 33, 136, 37]] },
  // "llaway" — ascender loops trailing into the exit stroke.
  {
    start: [142, 47],
    curves: [
      [150, 30, 154, 17, 160, 13],
      [165, 10, 168, 18, 166, 29],
      [164, 39, 168, 47, 176, 45],
      [184, 43, 182, 30, 190, 26],
      [198, 22, 202, 33, 208, 39],
      [214, 45, 224, 43, 232, 32],
    ],
  },
  // Terminal flourish sweeping back beneath the name.
  {
    start: [232, 32],
    curves: [
      [228, 52, 190, 62, 128, 59],
      [78, 57, 40, 56, 22, 59],
    ],
  },
];

const CAMERON_FORTIER: Stroke[] = [
  // Capital C — one open bowl, its tail running on into the lower case.
  { start: [44, 14], curves: [[36, 4, 10, 8, 8, 28], [6, 46, 26, 54, 40, 46]] },
  // "ameron" — a small loop, three humps, an e-loop, r, o and n.
  {
    start: [40, 46],
    curves: [
      [46, 38, 52, 32, 58, 36],
      [63, 40, 58, 48, 53, 44],
      [49, 40, 58, 34, 63, 44],
      [66, 36, 70, 32, 73, 40],
      [75, 32, 79, 31, 81, 40],
      [83, 32, 87, 31, 89, 44],
      [92, 38, 100, 32, 102, 37],
      [104, 42, 95, 43, 96, 38],
      [98, 33, 104, 40, 108, 44],
      [111, 36, 114, 33, 118, 36],
      [121, 38, 120, 44, 126, 40],
      [131, 34, 136, 38, 132, 44],
      [128, 48, 126, 38, 136, 40],
      [140, 34, 144, 34, 146, 44],
    ],
  },
  // Capital F — a leaning stem, a sweeping top bar and a short crossbar.
  { start: [168, 8], curves: [[166, 24, 162, 40, 156, 56]] },
  { start: [150, 12], curves: [[162, 4, 182, 6, 196, 8]] },
  { start: [156, 30], curves: [[162, 28, 170, 28, 176, 29]] },
  // "ortier" — o, r, a tall t, i, e and r, out into the exit stroke.
  {
    start: [176, 40],
    curves: [
      [180, 32, 188, 32, 186, 40],
      [184, 46, 176, 44, 182, 36],
      [186, 34, 192, 36, 196, 42],
      [198, 34, 202, 32, 206, 36],
      [208, 26, 210, 16, 211, 14],
      [212, 24, 210, 38, 216, 44],
      [220, 38, 222, 34, 224, 40],
      [226, 36, 232, 34, 236, 40],
      [240, 34, 242, 32, 246, 38],
      [250, 44, 256, 40, 262, 32],
    ],
  },
  // The t's crossbar and the i's dot.
  { start: [204, 26], curves: [[210, 24, 216, 24, 222, 26]] },
  { start: [224, 28], curves: [[225, 27, 226, 27, 227, 28]] },
  // Terminal flourish sweeping back beneath the name.
  { start: [262, 32], curves: [[258, 54, 210, 62, 140, 59], [90, 57, 50, 56, 30, 59]] },
];

/** Case- and space-insensitive, so "Cameron  Fortier " still finds his. */
function signatoryKey(name: string): string {
  return name.trim().replace(/\s+/g, " ").toLowerCase();
}

const SIGNATURES: Record<string, Stroke[]> = {
  [signatoryKey("Jason Allaway")]: JASON_ALLAWAY,
  [signatoryKey("Cameron Fortier")]: CAMERON_FORTIER,
};

/** The drawn signature for this signatory, or null when there is none. */
export function signatureFor(name: string | null): Stroke[] | null {
  return name ? SIGNATURES[signatoryKey(name)] ?? null : null;
}

/**
 * Turn the fields into an ordered list of draw ops.
 *
 * Left-aligned throughout: every block hangs off the same margin, which
 * is what lets a dense certificate — a topic list, two dates, a signature
 * block — read as one column instead of three centred islands.
 */
export function layoutCertificate(f: CertificateFields, measure: Measure): Op[] {
  const ops: Op[] = [];
  const right = PAGE_W - M;
  const colW = TEXT_W;

  // Watermark first, so the band and every later element sit over it.
  // Drawing it after the band would smear a pale word across solid
  // black instead of being hidden by it.
  if (f.watermark) {
    // Along the page's OWN diagonal, not a literal 45°: this page is
    // 1.41:1, so a 45° line does not run corner to corner and always
    // looks tipped rather than balanced.
    const angle = (Math.atan2(PAGE_H, PAGE_W) * 180) / Math.PI;
    const rad = (angle * Math.PI) / 180;
    const cos = Math.cos(rad);
    const sin = Math.sin(rad);
    const diagonal = Math.hypot(PAGE_W, PAGE_H);
    const at100 = measure(f.watermark, 100, "sans", "bold");
    const size = at100 > 0
      ? Math.min(170, ((diagonal * WATERMARK_SPAN) / at100) * 100)
      : 100;
    const w = measure(f.watermark, size, "sans", "bold");
    // Centre the GLYPH BLOCK, not the baseline. The glyphs stand above
    // the baseline, which at this angle pushes the block up and to the
    // left; centring the baseline alone ran the last letter off the
    // top-right corner.
    const rise = (size * 0.7) / 2;
    const midX = PAGE_W / 2 + rise * sin;
    const midY = PAGE_H / 2 + rise * cos;
    ops.push({
      k: "text", x: midX - (w / 2) * cos, y: midY + (w / 2) * sin,
      text: f.watermark, size, font: "sans", weight: "bold",
      colour: INK, alpha: 0.055, angle,
    });
  }

  // Full-bleed band down the left edge. This is the whole visual
  // identity of the page: with it, the certificate needs no ornamental
  // border, which is what made the first version look like a template.
  ops.push({ k: "fill", x: 0, y: 0, w: BAND, h: PAGE_H, colour: INK });
  // One hairline inset, well clear of the band — enough to frame the
  // page for print without adding chrome.
  ops.push({
    k: "rect", x: BAND + 22, y: 22, w: PAGE_W - BAND - 44, h: PAGE_H - 44,
    lw: 0.4, colour: RULE,
  });

  let y = 96;

  ops.push({
    k: "text", x: M, y, text: CREDENTIAL_WORDS[f.credential].heading,
    size: 10, font: "sans", weight: "bold", colour: MUTED, tracking: 3.2,
  });

  y += 18;
  ops.push({ k: "fill", x: M, y: y - 3, w: 46, h: 3, colour: INK });

  y += 48;
  ops.push({
    k: "text", x: M, y, text: f.recipient,
    size: 36, font: "serif", weight: "bold", colour: INK,
  });

  if (f.organisation) {
    y += 21;
    ops.push({
      k: "text", x: M, y, text: f.organisation,
      size: 11.5, font: "sans", weight: "normal", colour: MUTED, tracking: 0.3,
    });
    y += 28;
  } else {
    y += 36;
  }

  // Body in sans: a page this dense reads cleaner without serifs, and
  // it lets the serif name carry the formality on its own.
  for (const line of wrap(f.lead, colW, 11.5, "sans", "normal", measure)) {
    ops.push({ k: "text", x: M, y, text: line, size: 11.5, font: "sans", weight: "normal", colour: INK });
    y += 17;
  }

  // The course title, SET as a title. It used to run inline in the
  // sentence, where the one thing the certificate is actually for was
  // the least visible thing on the page.
  {
    y += 16;
    const titleText = f.courseTitle.toUpperCase();
    // Fit rather than guess: drop a point at a time until it sits on one
    // line, so a longer credential name shrinks instead of wrapping and
    // leaving its dash dangling at a line end.
    const avail = right - M;
    let size = 19;
    while (size > 12 && measure(titleText, size, "sans", "bold") > avail) size -= 0.5;
    for (const line of wrap(titleText, avail, size, "sans", "bold", measure)) {
      ops.push({
        k: "text", x: M, y, text: line, size,
        font: "sans", weight: "bold", colour: INK, tracking: 0.4,
      });
      y += size * 1.25;
    }
    y += 6;
  }

  if (f.proficiency) {
    for (const line of wrap(f.proficiency, colW, 11.5, "sans", "normal", measure)) {
      ops.push({ k: "text", x: M, y, text: line, size: 11.5, font: "sans", weight: "normal", colour: INK });
      y += 17;
    }
  }

  // Topic list — two columns once there are enough to justify it, so a
  // six-module course doesn't push the signature off the page.
  if (f.topics.length > 0) {
    y += 12;
    const twoCol = f.topics.length > 4;
    const gap = 30;
    const itemW = twoCol ? (colW - gap) / 2 : colW;
    const rows = twoCol ? Math.ceil(f.topics.length / 2) : f.topics.length;
    const top = y;
    f.topics.forEach((t, i) => {
      const col = twoCol && i >= rows ? 1 : 0;
      const row = twoCol ? i % rows : i;
      const x = M + col * (itemW + gap);
      const ty = top + row * 17;
      // A small square rather than a dash: it echoes the band and the
      // rule under the eyebrow instead of introducing a third mark.
      ops.push({ k: "fill", x, y: ty - 5.5, w: 4, h: 4, colour: ACCENT });
      ops.push({
        k: "text", x: x + 13, y: ty,
        // One line per topic: a wrapped bullet would break the grid, so
        // an over-long topic is the author's to shorten.
        text: t, size: 10.5, font: "sans", weight: "normal", colour: INK,
      });
    });
    y = top + rows * 17;
  }

  // The capstone, in italics under the topics: it is the thing the
  // learner actually built, so it earns its own line rather than
  // disappearing into the list above.
  if (f.capstone) {
    y += 22;
    for (const line of wrap(f.capstone, colW, 10.5, "serif", "italic", measure)) {
      ops.push({ k: "text", x: M, y, text: line, size: 10.5, font: "serif", weight: "italic", colour: MUTED });
      y += 14;
    }
    y -= 14;
  }

  // Dates, small and muted so they read as metadata rather than as the
  // point of the page.
  y += 28;
  ops.push({
    k: "text", x: M, y, text: `AWARDED ${f.issuedOn.toUpperCase()}`,
    size: 8.5, font: "sans", weight: "bold", colour: MUTED, tracking: 1.2,
  });
  if (f.expiresOn) {
    ops.push({
      k: "text", x: M + 190, y, text: `VALID UNTIL ${f.expiresOn.toUpperCase()}`,
      size: 8.5, font: "sans", weight: "bold", colour: MUTED, tracking: 1.2,
    });
  }

  // Signature block, anchored to the foot rather than following the
  // content, so the page shape stays stable across courses.
  if (f.signatoryName) {
    const ruleY = PAGE_H - 112;
    const scale = 0.56;
    const topY = ruleY - 40;
    for (const stroke of signatureFor(f.signatoryName) ?? []) {
      ops.push({
        k: "path",
        start: [M + stroke.start[0] * scale, topY + stroke.start[1] * scale],
        curves: stroke.curves.map(([a, b, c, d, e, g]) => [
          M + a * scale, topY + b * scale,
          M + c * scale, topY + d * scale,
          M + e * scale, topY + g * scale,
        ]) as Array<[number, number, number, number, number, number]>,
        lw: 1.4,
        colour: SIG_INK,
      });
    }
    ops.push({ k: "fill", x: M, y: ruleY, w: 250, h: 0.7, colour: RULE });
    ops.push({
      k: "text", x: M, y: ruleY + 16, text: f.signatoryName,
      size: 11, font: "sans", weight: "bold", colour: INK,
    });
    if (f.signatoryTitle) {
      let ty = ruleY + 29;
      for (const line of wrap(f.signatoryTitle, 250, 8.5, "sans", "normal", measure)) {
        ops.push({ k: "text", x: M, y: ty, text: line, size: 8.5, font: "sans", weight: "normal", colour: MUTED });
        ty += 11;
      }
    }
  }

  // The seal. A certificate with a signature on the left and nothing on
  // the right reads as a letter; this is the counterweight, and it sits
  // where a wax seal traditionally would.
  {
    // Far enough in from the right margin that the caption centred
    // beneath it has room — at PAGE_W - 148 the title ran off the page,
    // because a centred run needs twice its overhang on BOTH sides.
    const cx = PAGE_W - 186;
    const cy = PAGE_H - 214;
    ops.push({ k: "circle", cx, cy, r: 62, colour: RULE, style: "stroke", lw: 0.6 });
    ops.push({ k: "circle", cx, cy, r: 54, colour: INK, style: "fill" });
    ops.push({
      k: "text", x: cx, y: cy + 3, text: "P",
      size: 46, font: "serif", weight: "bold", colour: "#ffffff", centred: true,
    });
    // Centred HERE, not by the backend: it is tracked, and neither backend
    // centres a tracked run. The canvas steps it glyph by glyph from x, so
    // `centred` started the word at the seal's centre and ran it out of
    // the disc; jsPDF centres on the untracked width, leaving it ~9pt
    // right. The visible run is the glyphs plus a gap between each pair.
    const seal = CREDENTIAL_WORDS[f.credential].seal;
    const track = 1.8;
    const sealW = measure(seal, 7, "sans", "bold") + track * (seal.length - 1);
    ops.push({
      k: "text", x: cx - sealW / 2, y: cy + 26, text: seal,
      size: 7, font: "sans", weight: "bold", colour: "#ffffff",
      tracking: track,
    });
    // Break AT the dash and drop it: the line break already says what
    // the dash said, and left in it dangles at the end of line one.
    // Untracked, because `wrap` measures without letter-spacing and a
    // tracked line wraps to a width it then exceeds.
    let ty = cy + 86;
    const caption = f.courseTitle.toUpperCase().split(/\s+[-–—]\s+/);
    for (const line of caption.flatMap((part) => wrap(part, 168, 7, "sans", "bold", measure))) {
      ops.push({
        k: "text", x: cx, y: ty, text: line,
        size: 7, font: "sans", weight: "bold", colour: MUTED, centred: true,
      });
      ty += 10;
    }
  }

  // Verification, tucked into the bottom-right corner inside the frame
  // rather than sitting on the text margin: it is a filing reference,
  // not part of the composition. Small, so the certificate can still be
  // checked against the results sheet without trusting the paper. The
  // reference only; the score is not printed.
  const ref = `REF ${f.attemptId}`;
  ops.push({
    k: "text", x: PAGE_W - 46 - measure(ref, 7.5, "sans", "normal"),
    y: PAGE_H - 36, text: ref,
    size: 7.5, font: "sans", weight: "normal", colour: MUTED,
  });

  return ops;
}

// ── Backends ────────────────────────────────────────────────────────

/**
 * Draw the certificate and return the PDF bytes.
 *
 * jsPDF is imported dynamically so it stays out of the initial bundle:
 * only a learner who passes ever needs it, and this app's whole premise
 * is leaving the VM's RAM to Pentaho.
 */
export async function renderCertificatePdf(f: CertificateFields): Promise<Uint8Array<ArrayBuffer>> {
  const { jsPDF } = await import("jspdf");
  const doc = new jsPDF({ orientation: "landscape", unit: "pt", format: "a4" });

  const pdfFont = (font: Font) => (font === "serif" ? "times" : "helvetica");
  // Graphics state is global in a PDF, so an alpha has to be pushed and
  // popped around the one thing that wants it — otherwise the watermark
  // makes every later element translucent too.
  const gs = (a: number) =>
    (doc as unknown as { GState: (o: { opacity: number }) => unknown }).GState({ opacity: a });
  const setGs = (v: unknown) =>
    (doc as unknown as { setGState: (g: unknown) => void }).setGState(v);
  const withAlpha = (alpha: number | undefined, draw: () => void) => {
    if (alpha === undefined || alpha >= 1) { draw(); return; }
    setGs(gs(alpha));
    draw();
    setGs(gs(1));
  };
  const measure: Measure = (text, size, font, weight) => {
    doc.setFont(pdfFont(font), weight);
    doc.setFontSize(size);
    return doc.getTextWidth(text);
  };

  for (const op of layoutCertificate(f, measure)) {
    switch (op.k) {
      case "rect":
        doc.setDrawColor(op.colour);
        doc.setLineWidth(op.lw);
        doc.rect(op.x, op.y, op.w, op.h);
        break;
      case "fill":
        doc.setFillColor(op.colour);
        withAlpha(op.alpha, () => doc.rect(op.x, op.y, op.w, op.h, "F"));
        break;
      case "circle":
        if (op.style === "fill") doc.setFillColor(op.colour);
        else { doc.setDrawColor(op.colour); doc.setLineWidth(op.lw ?? 1); }
        doc.circle(op.cx, op.cy, op.r, op.style === "fill" ? "F" : "S");
        break;
      case "line":
        doc.setDrawColor(op.colour);
        doc.setLineWidth(op.lw);
        doc.line(op.x1, op.y1, op.x2, op.y2);
        break;
      case "text":
        doc.setFont(pdfFont(op.font), op.weight);
        doc.setFontSize(op.size);
        doc.setTextColor(op.colour);
        doc.setCharSpace(op.tracking ?? 0);
        withAlpha(op.alpha, () =>
          doc.text(op.text, op.x, op.y, {
            ...(op.angle ? { angle: op.angle } : {}),
            ...(op.centred ? { align: "center" as const } : {}),
          }));
        doc.setCharSpace(0);
        break;
      case "path": {
        doc.setDrawColor(op.colour);
        doc.setLineWidth(op.lw);
        // jsPDF's `lines` takes deltas from the running point, so the
        // absolute control points are converted as the stroke is walked.
        let cx = op.start[0];
        let cy = op.start[1];
        const rel = op.curves.map(([a, b, c, d, e, g]) => {
          const seg = [a - cx, b - cy, c - cx, d - cy, e - cx, g - cy];
          cx = e; cy = g;
          return seg;
        });
        doc.lines(rel, op.start[0], op.start[1], [1, 1], "S", false);
        break;
      }
    }
  }

  return new Uint8Array(doc.output("arraybuffer")) as Uint8Array<ArrayBuffer>;
}

/**
 * Draw the same certificate onto a canvas, for the on-screen preview.
 *
 * `scale` maps A4-landscape points onto device pixels; the caller sizes
 * the canvas and passes the ratio, so a thumbnail and a full-size render
 * are the same code path.
 */
export function drawCertificate(
  ctx: CanvasRenderingContext2D,
  f: CertificateFields,
  scale: number,
): void {
  const face = (font: Font) =>
    font === "serif" ? 'Georgia, "Times New Roman", serif' : 'Inter, Arial, sans-serif';
  const cssFont = (size: number, font: Font, weight: Weight) =>
    `${weight === "italic" ? "italic " : ""}${weight === "bold" ? "700" : "400"} ${size}px ${face(font)}`;
  const measure: Measure = (text, size, font, weight) => {
    ctx.font = cssFont(size, font, weight);
    return ctx.measureText(text).width;
  };

  ctx.save();
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, PAGE_W * scale, PAGE_H * scale);
  ctx.scale(scale, scale);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  for (const op of layoutCertificate(f, measure)) {
    switch (op.k) {
      case "rect":
        ctx.strokeStyle = op.colour;
        ctx.lineWidth = op.lw;
        ctx.strokeRect(op.x, op.y, op.w, op.h);
        break;
      case "fill":
        ctx.save();
        ctx.globalAlpha = op.alpha ?? 1;
        ctx.fillStyle = op.colour;
        ctx.fillRect(op.x, op.y, op.w, op.h);
        ctx.restore();
        break;
      case "circle":
        ctx.beginPath();
        ctx.arc(op.cx, op.cy, op.r, 0, Math.PI * 2);
        if (op.style === "fill") { ctx.fillStyle = op.colour; ctx.fill(); }
        else { ctx.strokeStyle = op.colour; ctx.lineWidth = op.lw ?? 1; ctx.stroke(); }
        break;
      case "line":
        ctx.strokeStyle = op.colour;
        ctx.lineWidth = op.lw;
        ctx.beginPath();
        ctx.moveTo(op.x1, op.y1);
        ctx.lineTo(op.x2, op.y2);
        ctx.stroke();
        break;
      case "text": {
        ctx.save();
        ctx.globalAlpha = op.alpha ?? 1;
        ctx.fillStyle = op.colour;
        ctx.font = cssFont(op.size, op.font, op.weight);
        ctx.textAlign = op.centred ? "center" : "left";
        if (op.angle) {
          // Canvas rotates clockwise for a positive angle; the op is
          // counter-clockwise (jsPDF's convention), so the sign flips.
          ctx.translate(op.x, op.y);
          ctx.rotate((-op.angle * Math.PI) / 180);
          ctx.translate(-op.x, -op.y);
        }
        if (op.tracking) {
          // Canvas `letterSpacing` isn't universally supported, so the
          // tracked eyebrow is stepped glyph by glyph to match the PDF.
          let x = op.x;
          for (const ch of op.text) {
            ctx.fillText(ch, x, op.y);
            x += ctx.measureText(ch).width + op.tracking;
          }
        } else {
          ctx.fillText(op.text, op.x, op.y);
        }
        ctx.textAlign = "left";
        ctx.restore();
        break;
      }
      case "path":
        ctx.strokeStyle = op.colour;
        ctx.lineWidth = op.lw;
        ctx.beginPath();
        ctx.moveTo(op.start[0], op.start[1]);
        for (const [a, b, c, d, e, g] of op.curves) ctx.bezierCurveTo(a, b, c, d, e, g);
        ctx.stroke();
        break;
    }
  }
  ctx.restore();
}
