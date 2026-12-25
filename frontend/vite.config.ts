import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

import pkg from "./package.json";
import { DEFAULT_EDITION, resolveEdition } from "./src/editions";

// The UI's own version, baked in at build time - the same thing the Content
// Editor does with its __APP_VERSION__. The backend reports its version over
// the API; carrying the UI's separately is what lets the status bar notice a
// stale bundle served by a newer backend, or the other way round.
const appVersion: string = pkg.version;

/*
 * The Exam Bank's front end. A plain browser app that talks to the
 * FastAPI backend (`python -m exam_bank.api`, port 7788) over HTTP and
 * holds no business logic of its own — the bank, the generator and the
 * exporters all live in Python and are reached through the API.
 *
 * Ports: 7789 pairs with the 7788 backend, and both sit well clear of the
 * other Pentaho apps on this machine. 5273 is the Content Editor's Vite and
 * 5681 is Media Studio's; Media Studio already had to move off 5273 once
 * because of that collision, so this app does not go near either.
 *
 * The dev server proxies /api so the front end is same-origin while it is
 * being developed. The API does allow cross-origin calls from localhost, but
 * relying on that would mean developing against a different origin policy
 * than the one the built app runs under.
 */

// Which edition this build is (src/editions.ts; the back end's half is
// exam_bank/edition.py). The back end, the Content Editor and the Content
// Manager read the same
// variable, so one setting decides all of them. A name that is no edition
// stops the build, and the tests, here. Read off globalThis because the
// front end's types have no Node.
const editionName =
  (globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env
    .VITE_PCM_EDITION ?? "";
const edition = resolveEdition(editionName);

export default defineConfig({
  plugins: [
    react(),
    {
      // index.html is written for the default edition. Its title shows
      // until the app draws, and the installer build reads it back to
      // check which edition the pages were built as.
      name: "peb-edition-page",
      transformIndexHtml: (html: string) =>
        html.replace(/<title>[^<]*<\/title>/, `<title>${edition.appName}</title>`),
    },
  ],
  // The tab's icon and the suite badge are art, so each edition has its own
  // folder of them: public/ is the default's, public-<edition>/ another's.
  publicDir: edition.id === DEFAULT_EDITION ? "public" : `public-${edition.id}`,
  define: {
    // Pinned to the value itself, an empty one included, so the choice in
    // src/edition.ts is settled at build time. This file is the tests'
    // config too, so they are pinned the same way.
    "import.meta.env.VITE_PCM_EDITION": JSON.stringify(editionName),
    __APP_VERSION__: JSON.stringify(appVersion),
  },
  server: {
    port: 7789,
    strictPort: true, // fail loudly rather than drift to another port
    proxy: {
      "/api": { target: "http://127.0.0.1:7788", changeOrigin: false },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test-setup.ts"],
    include: ["src/**/*.{test,spec}.{ts,tsx}"],
  },
});
