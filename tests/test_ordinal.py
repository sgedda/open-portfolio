import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SITE = HERE / "site"


def test_english_ordinal_suffixes():
    r = subprocess.run(
        ["npx", "tsx", "scripts/ordinal-selftest.ts"],
        cwd=SITE,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr