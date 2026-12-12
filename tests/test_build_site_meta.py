import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = os.path.join(HERE, "site", "public", "data", "meta.json")
BUILD = os.path.join(HERE, "engine", "build_site_data.py")


def test_build_site_meta_idempotent():
    before = open(META, "rb").read()
    env = {**os.environ, "OP_SKIP_FETCH": "1"}
    r = subprocess.run([sys.executable, BUILD], cwd=HERE, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    after = open(META, "rb").read()
    assert before == after, "build_site_data.py must reproduce committed meta.json byte-for-byte"