import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { extractRulebookDraftingNote, renderMarkdown } from "../src/lib/markdown.ts";

const ROOT = join(import.meta.dirname, "../../portfolios/open-portfolio");

function assertClean(html: string, name: string) {
  if (html.includes("|---")) {
    throw new Error(`${name}: rendered HTML still contains literal pipe-table markup`);
  }
  if (/<p>&gt;/.test(html)) {
    throw new Error(`${name}: blockquote appears as literal '>' paragraph text`);
  }
}

function checkFile(rel: string) {
  const md = readFileSync(join(ROOT, rel), "utf8");
  if (rel === "rulebook.md") {
    const { body, drafting } = extractRulebookDraftingNote(md);
    assertClean(renderMarkdown(body), rel);
    if (drafting) assertClean(renderMarkdown(drafting), rel + " (drafting notes)");
    return;
  }
  assertClean(renderMarkdown(md), rel);
}

const staticFiles = [
  "rulebook.md",
  "crash-playbook.md",
  "compliance.md",
  "ledger/changelog.md",
];

for (const f of staticFiles) checkFile(f);

for (const fn of readdirSync(join(ROOT, "theses"))) {
  if (fn.endsWith(".md") && fn !== "README.md") {
    checkFile(`theses/${fn}`);
  }
}

console.log("markdown verify OK:", staticFiles.length + readdirSync(join(ROOT, "theses")).filter((f) => f.endsWith(".md")).length, "files");