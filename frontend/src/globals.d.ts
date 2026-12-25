/** The UI's version, from frontend/package.json at build time (vite.config.ts). */
declare const __APP_VERSION__: string;

interface ImportMetaEnv {
  /** The edition this build is: pinned by vite.config.ts from the
   *  environment, for the build and the tests alike. See src/edition.ts. */
  readonly VITE_PCM_EDITION?: string;
}
