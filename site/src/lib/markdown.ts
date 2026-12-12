import GithubSlugger from "github-slugger";
import { marked } from "marked";

const REPO =
  "https://github.com/sgedda/open-portfolio/blob/main/portfolios/open-portfolio";

const SITE_PAGES: Record<string, string> = {
  "compliance.md": "/disclaimer",
  "ledger/changelog.md": "/changelog",
  "crash-playbook.md": "/crash-playbook",
  "rulebook.md": "/rulebook",
  "benchmark.md": `${REPO}/benchmark.md`,
  "strategy.md": `${REPO}/strategy.md`,
  "valuation.md": `${REPO}/valuation.md`,
  "volatility.md": `${REPO}/volatility.md`,
  "ledger-schema.md": `${REPO}/ledger-schema.md`,
  "universe.csv": `${REPO}/universe.csv`,
  "portfolio.config.yaml": `${REPO}/portfolio.config.yaml`,
};

export function resolveMdLink(href: string): string {
  const clean = href.replace(/^\.\//, "");
  if (clean.startsWith("http://") || clean.startsWith("https://")) return href;
  if (SITE_PAGES[clean]) return SITE_PAGES[clean];
  if (clean.startsWith("theses/") && clean.endsWith(".md")) {
    return `/theses/${clean.slice("theses/".length, -3)}`;
  }
  if (/\.(md|csv|yaml|yml)$/i.test(clean)) {
    return `${REPO}/${clean}`;
  }
  return href;
}

function linkifyCodeFiles(html: string): string {
  return html.replace(/<code>([^<]+)<\/code>/g, (_m, inner: string) => {
    const t = inner.trim();
    if (!/\.(md|csv|yaml|yml)$/i.test(t)) return `<code>${inner}</code>`;
    const url = resolveMdLink(t);
    if (url === t) return `<code>${inner}</code>`;
    return `<code><a href="${url}">${inner}</a></code>`;
  });
}

function headingPlainText(inner: string): string {
  return inner
    .replace(/<[^>]+>/g, "")
    .replace(/&quot;/g, '"')
    .replace(/&amp;/g, "&")
    .replace(/&#39;/g, "'")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .trim();
}

function addHeadingIds(html: string): string {
  const slugger = new GithubSlugger();
  return html.replace(/<h([2-4])>([\s\S]*?)<\/h\1>/g, (_m, level: string, inner: string) => {
    const text = headingPlainText(inner);
    const id = slugger.slug(text);
    return `<h${level} id="${id}"><a class="heading-anchor" href="#${id}" aria-hidden="true">#</a> ${inner}</h${level}>`;
  });
}

marked.setOptions({ gfm: true, breaks: false });

marked.use({
  renderer: {
    link({ href, title, text }) {
      const url = href ? resolveMdLink(href) : "";
      const t = title ? ` title="${title}"` : "";
      const ext = url.startsWith("http") && !url.includes("github.com/sgedda/open-portfolio");
      const rel = ext ? ' rel="noopener noreferrer"' : "";
      const target = url.startsWith("http") ? ' target="_blank"' : "";
      return `<a href="${url}"${t}${target}${rel}>${text}</a>`;
    },
  },
});

function wrapTables(html: string): string {
  return html.replace(/<table>/g, '<div class="markdown-table-wrap"><table>').replace(/<\/table>/g, "</table></div>");
}

export function renderMarkdown(source: string): string {
  const raw = marked.parse(source, { async: false }) as string;
  return wrapTables(addHeadingIds(linkifyCodeFiles(raw)));
}

/** Insert plain “In short” cards after rulebook h2 headings (does not alter binding text below). */
export function injectRulebookPlainSummaries(html: string, plainById: Record<string, string>): string {
  return html.replace(/<h2 id="([^"]+)">([\s\S]*?)<\/h2>/g, (full, id: string) => {
    const text = plainById[id];
    if (!text) return full;
    return `${full}<div class="rule-plain in-short card" role="note"><p><strong>In short:</strong> ${text}</p></div>`;
  });
}

export type TocItem = { num: string; title: string; id: string };

export function extractNumberedToc(md: string): TocItem[] {
  const slugger = new GithubSlugger();
  const items: TocItem[] = [];
  for (const m of md.matchAll(/^## ([\d]+a?)\.\s+(.+)$/gm)) {
    const num = m[1];
    const title = m[2].trim();
    const id = slugger.slug(`${num}. ${title}`);
    items.push({ num, title, id });
  }
  return items;
}

const RULEBOOK_TITLE_DRAFT =
  /^# Open Portfolio – Rulebook v2\.2 \(DRAFT for launch approval, pre-launch\)\s*$/m;
const RULEBOOK_TITLE_DISPLAY =
  "# Open Portfolio – Rulebook v2.2 (pre-launch, pending publication approval)";

/** Normalise legacy title if an older rulebook copy is rendered. */
export function rulebookDisplayTitle(md: string): string {
  return md.replace(RULEBOOK_TITLE_DRAFT, RULEBOOK_TITLE_DISPLAY);
}

export function extractRulebookDraftingNote(md: string): { body: string; drafting: string | null } {
  const lines = md.split("\n");
  let drafting: string | null = null;
  const out: string[] = [];
  for (const line of lines) {
    if (line.startsWith("> **Drafting note")) {
      drafting = line.replace(/^>\s?/, "");
      continue;
    }
    out.push(line);
  }
  const body = rulebookDisplayTitle(out.join("\n"));
  return { body, drafting };
}