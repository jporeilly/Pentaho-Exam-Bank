// The slice of the Content Manager's `src/content/types.ts` that the vendored
// certificate.ts imports. Hand-kept, NOT a verbatim copy: the full file is
// the whole course model and would drag in types this app never uses.
//
// certificate.ts and credential.ts beside it ARE verbatim copies; see
// ../README.md for how they are refreshed and how drift is caught.

/** A course's `completionCertificate` block from course.json. */
export interface CourseCertificate {
  /** The course name AS PRINTED. Falls back to the course title. */
  title?: string;
  /** Topics listed under the statement, one line each. */
  topics?: string[];
  /** Prose alternative to `topics`; ignored when `topics` is set. */
  skills?: string;
  /** One line naming the capstone, printed in italics. */
  capstone?: string;
  /** Pale word set large behind the content. */
  watermark?: string;
  /** Years valid from the issue date. Default 2; 0 never expires. */
  validYears?: number;
  /** Who the accreditation is signed by. */
  signatory?: { name?: string; title?: string };
  /** Lab checks re-run at issue in the Content Manager. Not used here. */
  requires?: { labChecks?: string[]; beforeExam?: boolean };
}

export interface ExamCandidate {
  name: string;
  email: string;
  company?: string;
  notes?: string;
  partnerId?: string;
}

export interface ModuleScore {
  module: string;
  score: number;
  total: number;
}

export interface ExamAttempt {
  attemptId: string;
  candidateId: string;
  courseId: string;
  role?: string;
  candidate: ExamCandidate;
  score: number;
  total: number;
  percentage: number;
  passed: boolean;
  submittedAt: string; // ISO 8601
  pending?: boolean;
  modules?: ModuleScore[];
  unmarked?: string[];
}
