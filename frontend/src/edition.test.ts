/**
 * The Exam Bank builds as editions, on the same switch as the Content
 * Manager and the Content Editor (frontend/src/editions.ts, and the back
 * end's half in exam_bank/edition.py). Run this file both ways:
 *
 *   npx vitest run
 *   node ../scripts/with-edition.mjs kilnmark npx vitest run
 *
 * Held here: the two editions share no name and agree with the back end's
 * copy; no product's name or terms are written into a page outside the
 * edition data (a count that may go down, never up); and the pages an
 * edition draws show none of the words that edition forbids.
 */
import { createElement } from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";
import { ChatPane } from "./ChatPane";
import { ImportPane } from "./ImportPane";
import { SettingsPane } from "./SettingsPane";
import { SideNav, navGroups } from "./SideNav";
import type { DocsMcpStatus, Health, ImportPreview, SettingsResponse } from "./api";
import { ACCREDITATION_SCREEN, edition, levelName } from "./edition";
import { EDITIONS, KILNMARK, PENTAHO, resolveEdition, type BankEdition } from "./editions";

// Read from disk. Not a static `node:fs` import: the front end's types have
// no Node, so the little that is used is typed here (as styles.tables.test.ts).
type Fs = {
  readFileSync(path: URL, encoding: "utf8"): string;
  readdirSync(path: URL, options: { recursive: true }): string[];
};
const fs = (await import(/* @vite-ignore */ `node:${"fs"}`)) as Fs;
// Node's own URL: under jsdom the global one is the browser's, which the
// file system does not take.
const { URL: FileURL } = (await import(/* @vite-ignore */ `node:${"url"}`)) as { URL: typeof URL };
const SRC = new FileURL("./", import.meta.url);
const at = (path: string) => new FileURL(path, SRC);

const escaped = (w: string) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** The forbidden words a text holds, as whole words, any case. */
function forbiddenIn(text: string, words: string[]): string[] {
  return words.filter((w) => new RegExp(`\\b${escaped(w)}\\b`, "i").test(text));
}

/** Every string a value holds, however deep. */
function strings(value: unknown): string[] {
  if (typeof value === "string") return [value];
  if (Array.isArray(value)) return value.flatMap(strings);
  if (value && typeof value === "object") return Object.values(value).flatMap(strings);
  return [];
}

describe("the bank's editions", () => {
  it("is the edition the build variable names", () => {
    expect(edition.id).toBe(import.meta.env.VITE_PCM_EDITION || "pentaho");
    expect(edition).toBe(EDITIONS[edition.id]);
  });

  it("takes the default when no edition is named, and refuses an unknown one", () => {
    expect(resolveEdition(undefined)).toBe(PENTAHO);
    expect(resolveEdition("")).toBe(PENTAHO);
    expect(resolveEdition("kilnmark")).toBe(KILNMARK);
    expect(() => resolveEdition("Kilnmark")).toThrow(/Unknown edition/);
    expect(() => resolveEdition("other")).toThrow(/Unknown edition/);
  });

  it("gives each edition its own names: the two share none", () => {
    const names = (e: BankEdition) => [e.id, e.appName, e.managerName, e.editorName, e.product, e.docsName];
    const all = Object.values(EDITIONS).flatMap(names);
    expect(new Set(all).size).toBe(all.length);
    // Nor does one edition's name appear inside another's words.
    for (const e of Object.values(EDITIONS)) {
      for (const other of Object.values(EDITIONS)) {
        if (other === e) continue;
        const { forbiddenWords: _own, ...words } = e;
        const found = strings(words).filter((s) => s.toLowerCase().includes(other.product.toLowerCase()));
        expect(found, `${e.id} names ${other.product}`).toEqual([]);
      }
    }
  });

  it("has a docs site exactly when it says the product has documentation to search", () => {
    for (const e of Object.values(EDITIONS)) {
      expect(e.docsHost !== "", e.id).toBe(e.hasProductDocs);
    }
  });

  it("decides the Accreditation screen at build time as the edition's data says", () => {
    // edition.ts compares the build variable against a fixed string, so the
    // screen's code is dropped from a build without it. That comparison and
    // the data must give one answer, for every edition.
    expect(ACCREDITATION_SCREEN).toBe(edition.accreditationScreen);
    for (const e of Object.values(EDITIONS)) {
      expect(e.accreditationScreen, e.id).toBe(e.id !== "kilnmark");
    }
  });

  it("spells the levels its own way", () => {
    expect(PENTAHO.levelNames).toEqual({ 1: "Practitioner", 2: "Specialty", 3: "Certified" });
    expect(KILNMARK.levelNames).toEqual({ 1: "Practitioner", 2: "Speciality", 3: "Certified" });
    expect(levelName(2, "whatever the back end sent")).toBe(edition.levelNames[2]);
    expect(levelName(9, "Nine")).toBe("Nine");
  });

  it("agrees with the back end's edition file", () => {
    // exam_bank/edition.py keeps its own copy for the routes, the prompts
    // and the gate. Two lists drift, so this reads the Python and compares.
    const py = fs
      .readFileSync(at("../../exam_bank/edition.py"), "utf8")
      .replace(/\r\n/g, "\n");
    for (const e of Object.values(EDITIONS)) {
      const block = new RegExp(`^${e.id.toUpperCase()} = Edition\\(\\n([\\s\\S]*?)^\\)`, "m").exec(py)?.[1] ?? "";
      expect(block, `${e.id} is not in edition.py`).not.toBe("");
      const field = (key: string) => new RegExp(`^\\s*${key}="([^"]*)"`, "m").exec(block)?.[1];
      const words = [...(/forbidden_words=\(([\s\S]*?)\)/.exec(block)?.[1] ?? "").matchAll(/"([^"]+)"/g)]
        .map((m) => m[1]);
      expect({
        id: field("id"),
        appName: field("app_name"),
        managerName: field("manager_name"),
        editorName: field("editor_name"),
        product: field("product"),
        docsHost: field("docs_host"),
        docsName: field("docs_name"),
        hasProductDocs: field("docs_url") !== "",
        forbiddenWords: words,
      }).toEqual({
        id: e.id,
        appName: e.appName,
        managerName: e.managerName,
        editorName: e.editorName,
        product: e.product,
        docsHost: e.docsHost,
        docsName: e.docsName,
        hasProductDocs: e.hasProductDocs,
        forbiddenWords: e.forbiddenWords,
      });
    }
  });
});

describe("the words an edition must not use", () => {
  for (const e of Object.values(EDITIONS)) {
    it(`${e.id}: none of its own words is forbidden`, () => {
      const { forbiddenWords, ...words } = e;
      const found = strings(words).flatMap((s) => forbiddenIn(s, forbiddenWords).map((w) => `${w} in "${s}"`));
      expect(found).toEqual([]);
    });
  }

  it("the check finds a forbidden word when there is one", () => {
    const forbidden = KILNMARK.forbiddenWords;
    expect(forbidden.length).toBeGreaterThan(0);
    expect(forbiddenIn(`Open in ${forbidden[0]}`, forbidden)).toEqual([forbidden[0]]);
    expect(forbiddenIn("a JOB ENTRY that hops", forbidden)).toEqual(["hops", "job entry"]);
    expect(forbiddenIn("Open the pipeline in the shop", forbidden)).toEqual([]);
  });
});

describe("product names written into the pages", () => {
  // A ratchet: the count of source lines that name a product, or use the
  // terms the Kilnmark edition forbids, may go down and never up. Every
  // line counts, comments included. Read: every .ts, .tsx, .css and .html
  // under src/ that is not a test, and index.html. Not read: the edition
  // data (editions.ts) and the vendored Content Manager code (vendor/,
  // which a drift test keeps identical to its source, and which a build
  // without the Accreditation screen does not carry).
  //
  // The forbidden words are matched as whole words, any case. The default
  // product's NAME is matched anywhere, so an identifier built on it counts
  // too. That is stricter than whole words, and it is what leaves a count:
  //
  //   14 lines, and none of them is text a person reads.
  //    - 10 are identifiers that are a contract with the back end, the same
  //      in every edition: the chat request's docs switch (2 in api.ts, 5 in
  //      ChatPane.tsx, where it is also the stored shape of the source
  //      switches), the source kind (1 in api.ts) and the grounding's
  //      second key (2 in api.ts: its declaration and the one accessor).
  //    - 3 are the switch itself in edition.ts: the import of both editions'
  //      constants and the comparison against the default edition's id.
  //    - 1 is index.html's <title>, written for the default edition and
  //      rewritten by vite.config.ts in every build.
  const KEPT: Record<string, number> = {
    "api.ts": 5,
    "ChatPane.tsx": 5,
    "edition.ts": 3,
    "../index.html": 1,
  };
  const CEILING = 14;

  const terms = KILNMARK.forbiddenWords.filter((w) => w !== PENTAHO.product);
  const NAMES = new RegExp(`${escaped(PENTAHO.product)}|\\b(${terms.map(escaped).join("|")})\\b`, "i");

  it("counts a product's terms, and a name inside an identifier", () => {
    expect(NAMES.test('placeholder="e.g. Install Spoon"')).toBe(true);
    expect(NAMES.test("const isPipeline = (n) => /\\.(ktr|kjb)$/i.test(n);")).toBe(true);
    expect(NAMES.test("/* a job entry */")).toBe(true);
    expect(NAMES.test("sources.pentahoDocs")).toBe(true);
    expect(NAMES.test("const shop = whoops(transformationally);")).toBe(false);
  });

  function leaks(): Map<string, string[]> {
    const files = fs
      .readdirSync(SRC, { recursive: true })
      .map((name) => name.replace(/\\/g, "/"))
      .filter((f) => /\.(tsx?|css|html)$/.test(f) && !/\.test\.tsx?$/.test(f))
      .filter((f) => f !== "editions.ts" && !f.startsWith("vendor/"));
    const out = new Map<string, string[]>();
    for (const file of [...files, "../index.html"]) {
      const lines = fs.readFileSync(at(file), "utf8").split(/\r?\n/);
      const hits = lines.flatMap((line, i) => (NAMES.test(line) ? [`${file}:${i + 1}: ${line.trim().slice(0, 100)}`] : []));
      if (hits.length) out.set(file, hits);
    }
    return out;
  }

  it("reads the pages it means to", () => {
    // A ratchet over no files passes blind.
    const read = fs.readdirSync(SRC, { recursive: true }).map((n) => n.replace(/\\/g, "/"));
    for (const f of ["App.tsx", "ChatPane.tsx", "styles.css", "vendor/pcm/components/certificate.ts"]) {
      expect(read, f).toContain(f);
    }
    expect(fs.readFileSync(at("../index.html"), "utf8")).toContain("<title>");
    // And it finds what is known to be there: the switch names both editions.
    expect(leaks().get("edition.ts")?.length ?? 0).toBeGreaterThan(0);
  });

  it(`is at most ${CEILING} lines, each in a file that is known to keep some`, () => {
    const found = leaks();
    const all = [...found.values()].flat();
    expect(Object.values(KEPT).reduce((a, b) => a + b, 0)).toBe(CEILING);
    expect(all.length, `\n${all.join("\n")}\n`).toBeLessThanOrEqual(CEILING);
    for (const [file, hits] of found) {
      expect(hits.length, `\n${hits.join("\n")}\n`).toBeLessThanOrEqual(KEPT[file] ?? 0);
    }
  });
});

// ── What the pages show ────────────────────────────────────────────────
//
// Drawn against a back end that answers with the DEFAULT edition's docs
// address and server name, as a bank with an old or a wrong config would.
// An edition with no documentation server must show none of it.

const SETTINGS: SettingsResponse = {
  settings: {
    sme_name: "Jo Bloggs",
    ai_provider: "ollama",
    anthropic_model: "claude-opus-5",
    openai_model: "gpt-4o",
    ollama_url: "http://localhost:11434",
    ollama_model: "gemma4:12b",
    ollama_enabled: true,
    ollama_num_ctx: 8192,
    docs_mcp_enabled: true,
    docs_mcp_url: `https://${PENTAHO.docsHost}/~gitbook/mcp`,
    pcm_courses_dir: "C:/courses",
    output_folder: "C:/bank/questions",
    duplicate_threshold: 0.85,
    validation_threshold: 0.7,
    questions_per_page: 25,
    default_difficulty: "Medium",
    default_bloom_level: "Apply",
    auto_export_on_save: true,
    default_export_format: "csv",
    auto_backup_enabled: false,
    auto_backup_interval_hours: 24,
    auto_backup_max_count: 5,
  },
  providerKeys: { anthropic: false, openai: false },
  envOverridden: [],
  envNames: {},
  choices: {
    providers: ["ollama", "anthropic", "openai"],
    difficulties: ["Easy", "Medium", "Hard"],
    bloomLevels: ["Remember", "Understand", "Apply"],
    pageSizes: [10, 25, 50, 100],
    exportFormats: [{ format: "csv", label: "CSV" }],
  },
  paths: { database: "C:/bank/db/exam_bank.db", config: "C:/bank/config/config.json" },
  autoExport: { target: "C:/bank/questions/exam-bank.csv", at: "", path: "", count: 0, error: "" },
  autoBackup: { at: "", path: "", pruned: 0, error: "" },
};

const MCP: DocsMcpStatus = {
  enabled: true, url: SETTINGS.settings.docs_mcp_url, ok: true,
  server: `${PENTAHO.product} MCP Server`, version: "0.27.2",
  tools: ["searchDocumentation"], ms: 640, searchTool: true, error: "",
};

const HEALTH: Health = {
  version: "0.1.0",
  database: { path: "C:/bank/db/exam_bank.db", exists: true, questions: 68, certifications: 2 },
  provider: { provider: "ollama", ok: true, model: "gemma4:12b", detail: "connected" },
  courses: { path: "C:/courses", configured: true },
  launch: { course: "", courseKnown: false, courseTitle: "", repoDisagreement: null },
};

const PREVIEW: ImportPreview = {
  filename: "questions.csv",
  format: "csv",
  formatLabel: "CSV",
  formatNote: "",
  count: 1,
  gradeable: 1,
  duplicates: 0,
  questions: [{
    question: {
      id: "q1", scenario: "", stem: "Which node reads a delimited file?",
      question_type: "single", key: "CSV source", keys: [], key_source_text: "",
      distractors: ["Table sink"], option_order: [], explanation: "", topic: "",
      tags: [], difficulty: "Medium", bloom_level: "Apply", certification_id: "",
      pool_order: -1, status: "draft", assigned_sme: "", review_history: [],
      version_history: [], updated_at: "",
    },
    problems: [], duplicate_of: "", duplicate_stem: "", duplicate_score: 0,
  }],
};

function mockBackend() {
  const calls: Array<{ path: string; body: unknown }> = [];
  vi.stubGlobal("fetch", (url: string, init?: RequestInit) => {
    const path = String(url);
    const isForm = typeof FormData !== "undefined" && init?.body instanceof FormData;
    calls.push({ path, body: isForm || !init?.body ? null : JSON.parse(String(init.body)) });
    const json = (body: unknown) =>
      Promise.resolve(new Response(JSON.stringify(body), { headers: { "Content-Type": "application/json" } }));
    if (path.includes("/api/chat")) {
      // An answer from a back end whose edition has no docs server: one
      // source searched, and no second half to its grounding at all.
      const done = { type: "done", answered: false, answer: "Nothing in this app's documentation covers that.",
                     sources: [], grounding: { app: { searched: true, found: 0 } } };
      return Promise.resolve(new Response(JSON.stringify(done) + "\n", {
        headers: { "Content-Type": "application/x-ndjson" },
      }));
    }
    if (path.includes("/api/health")) return json(HEALTH);
    if (path.includes("/api/docs-mcp/status")) return json(MCP);
    if (path.includes("/api/settings/gpu")) {
      return json({ ollama: true, model: "gemma4:12b", gpus: [], largestGpuGb: 0, models: [], loaded: [], advice: [] });
    }
    if (path.includes("/api/settings")) return json(SETTINGS);
    if (path.includes("/import/preview")) return json(PREVIEW);
    return json([]);
  });
  return calls;
}

/** What a person can read on the page: its text, and the words kept in
 *  tooltips, placeholders and labels. Not the values typed into its boxes. */
function shown(): string {
  const kept = [...document.body.querySelectorAll("*")].flatMap((el) =>
    ["title", "placeholder", "aria-label", "alt"].map((a) => el.getAttribute(a) ?? ""));
  return [document.body.textContent ?? "", ...kept].filter(Boolean).join("\n");
}

async function drawChat() {
  render(createElement(ChatPane, { onOpenDoc: () => {} }));
  await screen.findByText("Try one of these, or ask your own.");
}
async function drawSettings() {
  render(createElement(SettingsPane));
  await screen.findByText("Where things are");
}
async function drawImport() {
  render(createElement(ImportPane));
  const input = screen.getByLabelText("Question file") as HTMLInputElement;
  await userEvent.upload(input, new File(["stem,key\n"], "questions.csv", { type: "text/csv" }));
  await screen.findByText("Which node reads a delimited file?");
}
async function drawNav() {
  render(createElement(SideNav, { tab: "courses", onSelect: () => {} }));
}
async function drawApp() {
  render(createElement(App));
  await screen.findByText(/68 questions/);
}

beforeEach(() => window.localStorage.clear());
afterEach(() => {
  vi.unstubAllGlobals();
  window.localStorage.clear();
});

describe("what this edition's pages show", () => {
  const PAGES: Array<[string, () => Promise<void>]> = [
    ["AI Chat", drawChat],
    ["Settings", drawSettings],
    ["Import", drawImport],
    ["the navigation", drawNav],
    ["the app's frame", drawApp],
  ];

  for (const [name, draw] of PAGES) {
    it(`${name}: none of the words the edition forbids`, async () => {
      mockBackend();
      await draw();
      const text = shown();
      expect(text.length).toBeGreaterThan(20); // something was drawn
      expect(forbiddenIn(text, edition.forbiddenWords)).toEqual([]);
    });
  }

  it("the reading of a page finds a forbidden word in its text, and in a tooltip", () => {
    // The five checks above are only as good as `shown`.
    const word = KILNMARK.forbiddenWords[0];
    render(createElement("p", null, `Ask about ${word}'s products.`));
    expect(forbiddenIn(shown(), KILNMARK.forbiddenWords)).toEqual([word]);
    document.body.innerHTML = "";
    render(createElement("button", { title: "Open the kjb file" }, "Open"));
    expect(forbiddenIn(shown(), KILNMARK.forbiddenWords)).toEqual(["kjb"]);
  });

  it("puts the edition's first letter on the header's tile", async () => {
    mockBackend();
    await drawApp();
    expect(document.querySelector(".brand .tile")?.textContent?.trim()).toBe(edition.appName[0]);
  });
});

describe.skipIf(edition.hasProductDocs)("an edition whose product has no documentation server", () => {
  it("AI Chat offers this app's documentation, and only that", async () => {
    mockBackend();
    await drawChat();

    expect(document.querySelector(".lede")?.textContent).toBe(
      "Ask about the Exam Bank. Answers come only from this app's documentation, " +
        "and list the pages they were built from.",
    );
    const boxes = screen.getAllByRole("checkbox");
    expect(boxes).toHaveLength(1);
    expect(screen.getByRole("checkbox", { name: "This app's docs" })).toBeChecked();
    expect(screen.queryByText("off in Settings")).toBeNull();
    const starters = [...document.querySelectorAll(".chat-starters button")].map((b) => b.textContent);
    expect(starters).toEqual(edition.chatStarters);
  });

  it("AI Chat asks for one source, whatever an older build stored", async () => {
    // The source switches are kept in the window's storage. A stored
    // "product docs only" must not leave this edition with nothing to search.
    window.localStorage.setItem("peb-chat-sources", JSON.stringify({ appDocs: false, pentahoDocs: true }));
    const calls = mockBackend();
    await drawChat();

    await userEvent.click(screen.getByRole("button", { name: edition.chatStarters[0] }));
    await screen.findByText("Not covered.");
    const sent = calls.find((c) => c.path.includes("/api/chat"))!.body;
    expect(sent).toMatchObject({ appDocs: true, pentahoDocs: false });
    // Nor does it read Settings for a docs connection it does not have.
    expect(calls.some((c) => c.path.includes("/api/settings"))).toBe(false);
  });

  it("Settings shows no docs connection and no docs-check threshold, and contacts no docs site", async () => {
    const calls = mockBackend();
    await drawSettings();

    expect(screen.queryByText(edition.docsName)).toBeNull();
    expect(screen.queryByRole("textbox", { name: "MCP server" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Test connection" })).toBeNull();
    expect(screen.queryByText("Docs check threshold")).toBeNull();
    expect(screen.getByText("Duplicate threshold")).toBeInTheDocument();
    await waitFor(() => expect(calls.some((c) => c.path.includes("/api/settings/gpu"))).toBe(true));
    expect(calls.some((c) => c.path.includes("/api/docs-mcp"))).toBe(false);
  });

  it("Import offers no docs check", async () => {
    mockBackend();
    await drawImport();

    expect(screen.getByRole("button", { name: "Select all gradeable" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Check answers against/ })).toBeNull();
  });
});

describe.skipIf(edition.accreditationScreen)("an edition without the Accreditation screen", () => {
  it("has no Accreditation in the navigation, and no empty Learners group", async () => {
    mockBackend();
    await drawApp();

    expect(screen.queryByRole("button", { name: "Accreditation" })).toBeNull();
    expect(navGroups().map((g) => g.heading)).toEqual(["Content", "Questions", "System"]);
    expect(navGroups().flatMap((g) => g.items.map((i) => i.id))).not.toContain("accreditation");
  });
});
