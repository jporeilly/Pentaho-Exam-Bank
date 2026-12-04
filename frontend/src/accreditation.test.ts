import { describe, expect, it } from "vitest";

import type { AccreditingCourse } from "./api";
import { buildManualAccreditation, manualReference, today } from "./accreditation";
import { layoutCertificate } from "./vendor/pcm/components/certificate";

const COURSE: AccreditingCourse = {
  slug: "developer-di-practitioner",
  title: "Developer - DI Practitioner",
  level: 1,
  certificate: {
    title: "Pentaho Data Integration Developer - Practitioner Level",
    topics: ["Components and key concepts", "Flat files, databases and storage"],
    capstone: "Completed a capstone project.",
    validYears: 2,
    signatory: { name: "Cameron Fortier", title: "President Pentaho" },
    watermark: "PENTAHO",
  },
};

const ISSUE = { name: "Ada Lovelace", organisation: "Analytical Engines", issuedOn: "2026-12-01" };

/** Width by character count: enough for the layout to run without a font. */
const measure = (text: string, size: number) => text.length * size * 0.5;

describe("buildManualAccreditation", () => {
  it("prints what the course.json says, for the named recipient", () => {
    const f = buildManualAccreditation(COURSE, ISSUE)!;
    expect(f.credential).toBe("accreditation");
    expect(f.recipient).toBe("Ada Lovelace");
    expect(f.organisation).toBe("Analytical Engines");
    expect(f.courseTitle).toBe(COURSE.certificate.title);
    expect(f.lead).toBe("This confirms that Ada Lovelace has been accredited in");
    expect(f.topics).toEqual(COURSE.certificate.topics);
    expect(f.capstone).toBe("Completed a capstone project.");
    expect(f.watermark).toBe("PENTAHO");
    expect(f.signatoryName).toBe("Cameron Fortier");
    expect(f.issuedOn).toBe("1 December 2026");
    expect(f.expiresOn).toBe("1 December 2028");
    expect(f.filename).toBe(
      "pentaho-data-integration-developer-practitioner-level-accreditation-ada-lovelace.pdf",
    );
  });

  it("uses the course title when the block has none", () => {
    const f = buildManualAccreditation({ ...COURSE, certificate: {} }, ISSUE)!;
    expect(f.courseTitle).toBe("Developer - DI Practitioner");
    expect(f.signatoryName).toBeNull();
  });

  it("drops the organisation line when it is left blank", () => {
    expect(buildManualAccreditation(COURSE, { ...ISSUE, organisation: "  " })!.organisation).toBeNull();
  });

  it("refuses without a name or a real date", () => {
    expect(buildManualAccreditation(COURSE, { ...ISSUE, name: "  " })).toBeNull();
    expect(buildManualAccreditation(COURSE, { ...ISSUE, issuedOn: "" })).toBeNull();
    expect(buildManualAccreditation(COURSE, { ...ISSUE, issuedOn: "2026-02-31" })).toBeNull();
  });

  it("never expires when validYears is 0", () => {
    const course = { ...COURSE, certificate: { ...COURSE.certificate, validYears: 0 } };
    expect(buildManualAccreditation(course, ISSUE)!.expiresOn).toBeNull();
  });

  it("says course accreditation, never certificate, and prints no score", () => {
    const f = buildManualAccreditation(COURSE, ISSUE)!;
    const text = layoutCertificate(f, measure)
      .flatMap((op) => (op.k === "text" ? [op.text] : []))
      .join("\n");
    expect(text).toContain("COURSE ACCREDITATION");
    expect(text).toContain("ACCREDITED");
    expect(text.toLowerCase()).not.toContain("certif");
    expect(text).not.toMatch(/\d+\s*%/);
    expect(text).toContain(`REF ${f.attemptId}`);
  });
});

describe("manualReference", () => {
  it("is stable for the same issue and marked as hand-issued", () => {
    const a = manualReference(COURSE.slug, ISSUE);
    expect(a).toMatch(/^M-20261201-[0-9A-F]{8}$/);
    expect(manualReference(COURSE.slug, { ...ISSUE, name: " ada lovelace " })).toBe(a);
  });

  it("changes with the recipient, the course or the date", () => {
    const a = manualReference(COURSE.slug, ISSUE);
    expect(manualReference(COURSE.slug, { ...ISSUE, name: "Grace Hopper" })).not.toBe(a);
    expect(manualReference("other-course", ISSUE)).not.toBe(a);
    expect(manualReference(COURSE.slug, { ...ISSUE, issuedOn: "2026-12-02" })).not.toBe(a);
  });
});

it("today is the local calendar day", () => {
  expect(today(new Date(2026, 0, 5, 23, 30))).toBe("2026-01-05");
});
