import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RB = os.path.join(HERE, "portfolios", "open-portfolio", "rulebook.md")
SITE = os.path.join(HERE, "site")


def test_rulebook_toc_ids_match_rendered_slugs():
    """Regression: TOC hrefs must match GithubSlugger ids on rendered headings (incl. section numbers)."""
    py = r'''
const { readFileSync } = require("fs");
const { execFileSync } = require("child_process");
const { extractNumberedToc } = require("./src/lib/markdown.ts");
const md = readFileSync(process.argv[1], "utf8");
const toc = extractNumberedToc(md);
const node = JSON.parse(execFileSync("node", ["-e", `
const fs=require("fs");const G=require("github-slugger");
const Slugger=typeof G==='function'?G:G.default;const s=new Slugger();
const md=fs.readFileSync(process.argv[1],"utf8");const out=[];
for(const m of md.matchAll(/^## ([\\d]+a?)\\.\\s+(.+)$/gm)){
  out.push(s.slug(m[1]+". "+m[2].trim()));
}
console.log(JSON.stringify(out));
`, process.argv[1]], { encoding: "utf8" }));
const ids = toc.map((t) => t.id);
if (ids.length !== node.length || ids.some((id, i) => id !== node[i])) {
  console.error("toc", ids);
  console.error("node", node);
  process.exit(1);
}
'''
    r = subprocess.run(
        ["npx", "tsx", "-e", py, RB],
        cwd=SITE,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr