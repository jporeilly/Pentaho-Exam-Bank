// The Exam Bank's own words, per edition.
//
// The Content Manager and the Content Editor build as editions (their
// docs/EDITIONS.md): one code base, one build for each product's courses,
// chosen at build time by VITE_PCM_EDITION. The Exam Bank follows the
// same switch. This file is the pages' half; the back end's half is
// exam_bank/edition.py, and edition.test.ts holds the two to each other.
//
// Never write a product's name into a component. Add a field here and
// read it from `edition` (src/edition.ts). `edition.test.ts` counts the
// lines that still break this and fails when the count goes up.
//
// This file is plain data with no build variable in it, so the Vite
// config, the tests and scripts/with-edition.mjs can all read it. Each
// edition is its own constant, written out in full, and src/edition.ts
// compares against fixed strings, so a build carries one edition's words
// and drops the other's.

export type EditionId = "pentaho" | "kilnmark";

export interface BankEdition {
  id: EditionId;
  /** This app's name: the page title, the window. */
  appName: string;
  /** The learner's app whose courses the bank reads. */
  managerName: string;
  /** The authoring app that opens the bank for a course. */
  editorName: string;
  /** The product the courses teach. */
  product: string;
  /** Does the product have a documentation server the bank can search?
   *  Without one, AI Chat offers this app's own documentation only,
   *  Settings shows no docs connection and no docs-check threshold, and
   *  Import shows no docs check. Nothing falls back to another site. */
  hasProductDocs: boolean;
  /** The product's docs site, as named on screen. "" when it has none. */
  docsHost: string;
  /** "<product> documentation", as a heading. */
  docsName: string;
  /** AI Chat: the questions offered before the first one is asked. */
  chatStarters: string[];
  /** Is the Accreditation screen offered? It draws the document with the
   *  learner app's own code, which carries one product's seal. */
  accreditationScreen: boolean;
  /** A course level's name, by its number, as this edition spells it. */
  levelNames: Record<number, string>;
  /** The header tile's colour, as a hex colour. The letter on it is the
   *  name's first. */
  tileColour: string;
  /** Words this edition's pages never show. The back end's edition holds
   *  the same list for its prompts and its gate. */
  forbiddenWords: string[];
}

export const PENTAHO: BankEdition = {
  id: "pentaho",
  appName: "Pentaho Exam Bank",
  managerName: "Pentaho Content Manager",
  editorName: "Pentaho Content Editor",
  product: "Pentaho",
  hasProductDocs: true,
  docsHost: "docs.pentaho.com",
  docsName: "Pentaho documentation",
  chatStarters: [
    "How do I publish an exam so learners get it?",
    "What does draw headroom mean on the Report?",
    "Which ports does Pentaho Server use?",
    "How do I send an approved question back for review?",
  ],
  accreditationScreen: true,
  levelNames: { 1: "Practitioner", 2: "Specialty", 3: "Certified" },
  tileColour: "#000",
  forbiddenWords: [],
};

export const KILNMARK: BankEdition = {
  id: "kilnmark",
  appName: "Kilnmark Exam Bank",
  managerName: "Kilnmark Content Manager",
  editorName: "Kilnmark Content Editor",
  product: "Kilnmark",
  // Kilnmark has no documentation server yet. When it has one, give it
  // here and in exam_bank/edition.py, and the three screens show it.
  hasProductDocs: false,
  docsHost: "",
  docsName: "Kilnmark documentation",
  chatStarters: [
    "How do I publish an exam so learners get it?",
    "What does draw headroom mean on the Report?",
    "How do I import questions from a spreadsheet?",
    "How do I send an approved question back for review?",
  ],
  // The vendored drawing code carries the default edition's seal. Off
  // until the learner app's own Kilnmark document can be drawn here.
  accreditationScreen: false,
  levelNames: { 1: "Practitioner", 2: "Speciality", 3: "Certified" },
  tileColour: "#e6590c",
  forbiddenWords: [
    "Pentaho", "Kettle", "PDI", "Spoon", "Hop", "hops",
    "transformation", "transformations", "job entry", "job entries",
    "Hitachi", "Carte", "kjb", "ktr",
  ],
};

export const EDITIONS: Record<EditionId, BankEdition> = {
  pentaho: PENTAHO,
  kilnmark: KILNMARK,
};

export const DEFAULT_EDITION: EditionId = "pentaho";

function unknownEdition(value: string): never {
  throw new Error(`Unknown edition "${value}". Known editions: ${Object.keys(EDITIONS).join(", ")}.`);
}

/** The edition a name stands for. Empty means the default; an unknown
 *  name is an error, never a quiet fall back to another edition. */
export function resolveEdition(value: string | undefined | null): BankEdition {
  if (!value) return EDITIONS[DEFAULT_EDITION];
  return (EDITIONS as Record<string, BankEdition>)[value] ?? unknownEdition(value);
}
