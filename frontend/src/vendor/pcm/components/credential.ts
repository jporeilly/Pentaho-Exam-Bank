// What a course awards. The owner's terms:
//
//   - 2026-10-02: a course awards a COURSE ACCREDITATION, for completing
//     the capstone project and passing the exam. "Certification is level
//     3 only."
//   - 2026-11-10: that holds for a level-3 course too. Taken on its own,
//     the Installation course (level 3, Certified) "will generate an
//     accreditation and count to the overall certification". CERTIFICATION
//     is the Certified path as a whole, which no single course's exam
//     issues.
//
// So every course awards an accreditation, whatever its level. Until
// 2026-11-10 `credentialFor(3)` answered "certification", and the
// Installation course's exam form promised one. The certification words
// stay for the day the path itself issues its credential.
//
// Everything a learner reads about it - the PDF's heading, statement and
// seal, the results screen, the exam form, the welcome notice - takes its
// words from here, so no screen can call a Practitioner's accreditation a
// certificate again. The code keeps its old names (completionCertificate,
// certificate.ts): renaming the course.json key would break every course
// and the Content Editor for no learner-visible gain.

export type Credential = "accreditation" | "certification";

/** What passing a course awards: a course accreditation at every level
 *  (see above). `level` is still taken, so the callers that pass
 *  `course.level.number` say what the answer could one day depend on. */
export function credentialFor(_level: number | undefined): Credential {
  return "accreditation";
}

export interface CredentialWords {
  /** In running text: "your course accreditation", "your certification". */
  name: string;
  /** Printed across the top of the PDF. */
  heading: string;
  /** On the PDF's seal. */
  seal: string;
  /** The PDF's statement: "This confirms that <name> <statement>" <title>. */
  statement: string;
  /** In the downloaded file's name. */
  file: string;
}

export const CREDENTIAL_WORDS: Record<Credential, CredentialWords> = {
  accreditation: {
    name: "course accreditation",
    heading: "COURSE ACCREDITATION",
    seal: "ACCREDITED",
    statement: "has been accredited in",
    file: "accreditation",
  },
  certification: {
    name: "certification",
    heading: "CERTIFICATION",
    seal: "CERTIFIED",
    statement: "has been certified in",
    file: "certification",
  },
};
