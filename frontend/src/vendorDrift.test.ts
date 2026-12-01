// @vitest-environment node
/**
 * The vendored Content Manager certificate code must match the Content
 * Manager's own. A hand-issued accreditation is only "the same document a
 * learner gets" while these files are the same files.
 *
 * Compared with a Content Manager checkout when there is one (`PCM_REPO`,
 * else the sibling folder); skipped without one, so CI and an install build
 * still pass. Line endings are ignored: git may check either repo out CRLF.
 */
import { describe, expect, it } from "vitest";

// Not a static `node:fs` import: the frontend's types have no Node.
type Fs = {
  readFileSync(path: string | URL, encoding: "utf8"): string;
  existsSync(path: string | URL): boolean;
};
const fs = (await import(/* @vite-ignore */ `node:${"fs"}`)) as Fs;
const env = (globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env ?? {};

const here = new URL("./vendor/pcm/components/", import.meta.url);
const sibling = new URL("../../../Pentaho-Content-Manager/", import.meta.url);
const pcmRoot = env.PCM_REPO
  ? new URL(`file:///${env.PCM_REPO.replace(/\\/g, "/").replace(/^\/+/, "").replace(/\/?$/, "/")}`)
  : sibling;
const pcmComponents = new URL("src/components/", pcmRoot);
const present = fs.existsSync(new URL("certificate.ts", pcmComponents));

const lf = (s: string) => s.replace(/\r\n/g, "\n");

describe.skipIf(!present)("vendored Content Manager certificate code", () => {
  for (const file of ["certificate.ts", "credential.ts"]) {
    it(`${file} matches the Content Manager's`, () => {
      const ours = lf(fs.readFileSync(new URL(file, here), "utf8"));
      const theirs = lf(fs.readFileSync(new URL(file, pcmComponents), "utf8"));
      expect(ours === theirs, `${file} has drifted; see src/vendor/pcm/README.md`).toBe(true);
    });
  }
});
