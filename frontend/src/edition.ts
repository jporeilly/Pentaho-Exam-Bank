// This build's edition. The words are in src/editions.ts.
//
// vite.config.ts pins the variable to the value itself, for the build
// and for the tests, so the comparisons below are against fixed strings
// and the other edition's words are dropped from the bundle.
import { KILNMARK, PENTAHO, resolveEdition, type BankEdition } from "./editions";

export type { BankEdition, EditionId } from "./editions";

export const edition: BankEdition =
  import.meta.env.VITE_PCM_EDITION === "kilnmark"
    ? KILNMARK
    : !import.meta.env.VITE_PCM_EDITION || import.meta.env.VITE_PCM_EDITION === "pentaho"
      ? PENTAHO
      : resolveEdition(import.meta.env.VITE_PCM_EDITION);

/** Does this build carry the Accreditation screen?
 *
 *  The same answer as `edition.accreditationScreen` (edition.test.ts holds
 *  the two together), but compared against a fixed string here, so a build
 *  without the screen drops its code, and the vendored drawing code under
 *  it, from the bundle. A property read off the edition is not folded
 *  away at build time; this is. */
export const ACCREDITATION_SCREEN: boolean = import.meta.env.VITE_PCM_EDITION !== "kilnmark";

/** A course level's name as this edition spells it. `fallback` is the
 *  name the back end sent, used for a level the edition has no name for. */
export function levelName(number: number, fallback = ""): string {
  return edition.levelNames[number] ?? fallback;
}
