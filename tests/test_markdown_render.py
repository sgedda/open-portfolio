import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_site_markdown_renders_without_raw_gfm_artifacts():
    r = subprocess.run(
        ["npm", "run", "verify-markdown"],
        cwd=ROOT / "site",
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr