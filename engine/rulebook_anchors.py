"""Rulebook heading slugs (must match site markdown GithubSlugger)."""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.join(HERE, "..", "site")


def slugs_from_rulebook(rulebook_path: str) -> dict[str, str]:
    """Map normalized heading text -> slug id."""
    md = open(rulebook_path, encoding="utf-8").read()
    script = r"""
const fs = require('fs');
const G = require('github-slugger');
const Slugger = typeof G === 'function' ? G : G.default;
const slugger = new Slugger();
const md = fs.readFileSync(process.argv[1], 'utf8');
const out = {};
for (const line of md.split('\n')) {
  if (!/^#{2,3} /.test(line)) continue;
  const text = line.replace(/^#+\s+/, '').trim();
  out[text] = slugger.slug(text);
}
console.log(JSON.stringify(out));
"""
    r = subprocess.run(
        ["node", "-e", script, rulebook_path],
        cwd=SITE_DIR,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr or "slugger failed")
    return __import__("json").loads(r.stdout)


def href_for_subsection(rulebook_path: str, needle: str) -> str:
    """Find ### heading containing needle and return /rulebook/#slug."""
    slugs = slugs_from_rulebook(rulebook_path)
    for title, sid in slugs.items():
        if needle.lower() in title.lower():
            return f"/rulebook/#{sid}"
    raise KeyError(f"no rulebook heading matching {needle!r}")


def all_rulebook_slug_ids(rulebook_path: str) -> set[str]:
    return set(slugs_from_rulebook(rulebook_path).values())