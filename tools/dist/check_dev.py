"""Exercise a selected installation with dev.py run ENV -- python -IB tools/dist/check_dev.py."""

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import via


def read(path):
    return json.loads(Path(path).read_bytes())


def exercise():
    root = via.runtime_path()
    shutil.copytree(root / "examples/ford", "ford")
    store = os.environ["VIA_DEV_STORE"]
    ids, ran = {}, {}
    for name in ("base", "moved", "repeat", "cold", "restored"):
        extra = [] if name in ("base", "restored") else ["--change", "downstream", "--against", "base"]
        subprocess.run([sys.executable, "-IB", "-m", "via", "build", "ford/world.toml",
                        "--out", name, "--store", "cold-store" if name == "cold" else store, *extra],
                       check=True, timeout=60)
        subprocess.run(["via", "check", name], check=True, timeout=30)
        ids[name] = read(f"{name}/manifest.json")["id"]
        ran[name] = Counter(n["status"] for n in read(name + ".run.json")["nodes"])["ran"]
    changes = read("moved/changes.json")
    assert changes["against"]["id"] == ids["base"]
    assert any(e["name"] == "ford" and "moved" in e["what"] for e in changes["entries"])
    assert ids["moved"] == ids["repeat"] == ids["cold"] != ids["base"] == ids["restored"]
    assert ran["repeat"] < ran["cold"]
    for name in ("base", "restored"):
        subprocess.run([sys.executable, "-IB", root / "engines/gltf/export.py",
                        name, "--out", name + ".glb"], check=True, timeout=60)
    glb = Path("base.glb").read_bytes()
    assert glb == Path("restored.glb").read_bytes()
    print(json.dumps(dict(ids=ids, ran=ran, glb=sha256(glb).hexdigest(),
                          lints=read("base/diagnostics.json")["lints"])))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Via consumer ") as work:
        previous = Path.cwd()
        try:
            os.chdir(work)
            exercise()
        finally:
            os.chdir(previous)
