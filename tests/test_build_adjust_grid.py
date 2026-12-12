import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(HERE, "engine", "build_site_data.py")
GRID = os.path.join(HERE, "site", "public", "data", "adjust_grid.json")


def test_adjust_grid_unchanged_when_skip_fetch():
    before = open(GRID, "rb").read()
    assert len(before) > 500, "committed adjust_grid.json should be a full pin, not a stub"
    env = {**os.environ, "OP_SKIP_FETCH": "1"}
    r = subprocess.run([sys.executable, BUILD], cwd=HERE, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr + r.stdout
    after = open(GRID, "rb").read()
    assert before == after, "OP_SKIP_FETCH=1 must not overwrite committed adjust_grid.json"