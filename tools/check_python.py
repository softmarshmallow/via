"""Run the SDK, library and authoring tests from a checkout without an editable install."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
# Each directory runs in its own interpreter so its local helper names cannot
# shadow those of another example. Child processes inherit the same import roots.
SUITES = (
    "sdk/python/tests",
    "lib/appearance", "lib/building", "lib/land", "lib/land/caverns", "lib/map", "lib/masonry",
    "lib/review", "lib/town", "lib/vegetation", "lib/water", "lib/ways",
    "tools/caverns",
    "examples/craft", "examples/dunes", "examples/exchange", "examples/masonry/garden", "examples/masonry/trestle",
    "examples/rock", "examples/showreel", "examples/surface-review", "examples/vegetation",
    "engines/usd",
)


def main():
    exe = "via.exe" if os.name == "nt" else "via"
    via = Path(os.environ.get("VIA_BIN", ROOT / "target/release" / exe)).resolve()
    if not via.is_file():
        raise SystemExit("Build via-cli with cargo build --release -p via-cli or set VIA_BIN.")
    failed = []
    with tempfile.TemporaryDirectory() as scratch:
        env = dict(os.environ, VIA_BIN=str(via), VIA_TEST_EXE=str(via),
                   VIA_TEST_SOURCE=str(ROOT), VIA_LIB=str(ROOT / "lib"),
                   VIA_CONFIG_DIR=scratch, VIA_PYTHON=sys.executable,
                   PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
                   PYTHONPATH=os.pathsep.join(map(str, (ROOT, ROOT / "sdk/python", ROOT / "lib"))))
        suites = (*SUITES, "examples/bellport")
        if os.name != "nt":
            suites += ("tools/install",)
        for suite in suites:
            print(f"Testing {suite}", flush=True)
            if not list((ROOT / suite).glob("test*.py")):
                raise SystemExit(f"No test modules in {suite}")
            command = [sys.executable, "-B", "-m", "unittest"]
            if suite.startswith(("lib/", "tools/")):
                command.extend(".".join(p.with_suffix("").parts) for p in sorted(p.relative_to(ROOT) for p in (ROOT / suite).glob("test*.py")))
            else:
                command.extend(["discover", "-s", suite])
                # Other Bellport suites bind libraries from an installed wheel.
                if suite == "examples/bellport":
                    command.extend(["-p", "test_r*.py"])
            if subprocess.run(command, cwd=ROOT, env=env).returncode:
                failed.append(suite)
    if failed:
        raise SystemExit("Failed suites — " + ", ".join(failed))


if __name__ == "__main__":
    main()
