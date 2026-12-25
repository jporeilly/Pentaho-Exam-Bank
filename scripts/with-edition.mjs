#!/usr/bin/env node
// Run a command as one edition of the app.
//
//   node scripts/with-edition.mjs kilnmark npm run build
//
// Sets VITE_PCM_EDITION for the command, which is how the code learns
// which edition it is: the pages (frontend/src/edition.ts) and the back
// end (exam_bank/edition.py) read the same variable. An edition's
// installer build runs its frontend build through this script, so the
// words inside the app and the name on the installer cannot come from
// two different editions.
//
// The list of editions is read from the app's own source. A name it
// does not know stops the command before anything is built.
import { spawn } from "node:child_process";
import { EDITIONS } from "../frontend/src/editions.ts";

const [edition, ...command] = process.argv.slice(2);

if (!edition || command.length === 0) {
  console.error("Usage: node scripts/with-edition.mjs <edition> <command...>");
  process.exit(2);
}
if (!Object.hasOwn(EDITIONS, edition)) { // exact, lower case
  console.error(
    `Unknown edition "${edition}". Known editions: ${Object.keys(EDITIONS).join(", ")}.`,
  );
  process.exit(2);
}

// One string and a shell: `npm` is a .cmd shim on Windows, which
// spawn cannot start without one. An argument with a space or a quote
// in it is quoted again here, or "--title "Two Words"" would reach the
// command as two arguments.
const quoted = (arg) =>
  /^[\w@%+=:,./\\-]+$/.test(arg) ? arg : `"${arg.replace(/(["\\])/g, "\\$1")}"`;
const child = spawn(command.map(quoted).join(" "), {
  stdio: "inherit",
  shell: true,
  env: { ...process.env, VITE_PCM_EDITION: edition },
});
child.on("exit", (code, signal) => process.exit(signal ? 1 : (code ?? 1)));
child.on("error", (err) => {
  console.error(err.message);
  process.exit(1);
});
