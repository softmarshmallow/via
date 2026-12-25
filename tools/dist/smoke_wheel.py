"""Install and exercise one local libvia wheel outside the source checkout."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from smoke import PYTHON_CHECK, ROOT, WINDOWS, engine_version, read, require, runner, smoke_cli

SDK_CHECK = """\
from importlib.metadata import files, version
import io
import json
from pathlib import Path
import subprocess
import sys

import via
import viasdk
from viasdk import _wire

prefix = Path(sys.prefix).resolve()
for module in via, viasdk:
    assert Path(module.__file__).resolve().is_relative_to(prefix), module.__file__
assert version("libvia") == via.__version__ == viasdk.__version__
assert via.__all__ == viasdk.__all__
assert all(getattr(via, name) is getattr(viasdk, name) for name in via.__all__)

# The terrain console script is itself a protocol worker. The CLI's native
# terrain build separately checks the private binary used for named steps.
request = _wire.encode({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"protocol": via.PROTOCOL}})
result = subprocess.run([sys.argv[1]], input=request, stdout=subprocess.PIPE,
                        check=True, timeout=30)
reply = json.loads(_wire.read_frame(io.BytesIO(result.stdout)))
assert reply["id"] == 1 and reply["result"]["protocol"] == via.PROTOCOL, reply
assert reply["result"]["sdk"] == {"name": "via-step", "version": sys.argv[2]}, reply
assert via.runtime_path() == Path(via.__file__).resolve().parent / "_runtime"
assert via.runtime_path().resolve().is_relative_to(prefix), via.runtime_path()
assert "via.craft" not in sys.modules and "bpy" not in sys.modules
for name in ("review.geometry", "land.contact", "review.surfaces", "masonry.boundary",
             "appearance.measure", "appearance.transfer", "appearance.painted_wood", "appearance.recovery",
             "appearance.delivery", "appearance.placement"):
    library = via.library(name)
    assert via.library(name) is library
    assert Path(library.__file__).resolve() == via.runtime_path().joinpath("lib", *name.split(".")).with_suffix(".py")
for name in ("gltf", "usd"):
    exporter = via.runtime_path() / "engines" / name / "export.py"
    assert any(f.locate() == exporter for f in files("libvia")), f"Missing from libvia RECORD: {exporter}"
print(json.dumps([via.__version__, str(via.runtime_path())]))
"""

CRAFT_CHECK = """\
import os
from pathlib import Path
import sys
import unittest

from via import craft
assert Path(craft.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
os.environ["VIA_BIN"] = sys.argv.pop(1)
unittest.main(module=None)
"""


def install(wheel, work):
    venv = work / "venv"
    scripts = venv / ("Scripts" if WINDOWS else "bin")
    python = scripts / ("python.exe" if WINDOWS else "python")
    env = os.environ.copy()
    # Windows ARM64 CI pins the native interpreter to avoid x64 emulation.
    interpreter = env.get("UV_PYTHON") or "3.12"
    # Resolve dependencies from the artifact itself, with no project or editable install.
    subprocess.run(["uv", "venv", "--no-config", "--python", interpreter, venv],
                   cwd=work, env=env, check=True)
    subprocess.run(["uv", "pip", "install", "--no-config", "--python", python,
                    "--only-binary", ":all:", wheel],
                   cwd=work, env=env, check=True)
    subprocess.run(["uv", "pip", "check", "--no-config", "--python", python], cwd=work, env=env, check=True)
    return python


def smoke_wheel(wheel, work):
    python = install(wheel, work)
    run = runner(work)
    version = engine_version()

    def script(name):
        return python.with_name(name + ".exe" if WINDOWS else name)

    print(run(python, "-I", "-B", "-c", PYTHON_CHECK, python.parent.parent), flush=True)
    sdk, path = json.loads(run(python, "-I", "-B", "-c", SDK_CHECK, script("via-terrain"), version))
    print(f"libvia {sdk}", flush=True)
    bundle = Path(path)
    require(read(bundle / "via-distribution.json")["version"] == version, "Wrong engine version")
    require(not (bundle / "runtime/python").exists(), "Wheel contains a standalone Python runtime")
    actual = run(python, "-m", "via", "--version")
    require(actual == f"via {version}", f"Unexpected python -m via version {actual!r}")

    # Keep the fixture layout but no implementation beside the tests. Even
    # subprocesses that add the tests' parent must import the installed SDK.
    tests = work / "sdk/python/tests"
    tests.mkdir(parents=True)
    for source in (ROOT / "sdk/python/tests").glob("test*.py"):
        shutil.copyfile(source, tests / source.name)
    vectors = work / "spec/vectors/appearance"
    vectors.mkdir(parents=True)
    for name in ("rail.toml", "geometry.toml", "recovery.toml"):
        shutil.copyfile(ROOT / "spec/vectors/appearance" / name, vectors / name)
    output = run(python, "-I", "-B", "-m", "unittest", "discover", "-s", tests)
    print(output, flush=True)
    count = re.search(r"Ran (\d+) tests", output)
    require(count and int(count[1]) >= 40, "Incomplete SDK suite")
    # Exercise the editable copy from this wheel, including the installed CLI.
    drawings = shutil.copytree(bundle / "examples/craft", work / "craft")
    output = run(python, "-IB", "-c", CRAFT_CHECK, script("via"), "discover", "-v", "-s", drawings,
                 timeout=1200)
    print(output, flush=True)
    require(" ... skipped" not in output, "Installed Craft tests must run without skips")
    for case in ("test_parent_lift_and_undo", "test_command_selects_one_copy", "test_build_edit_restore",
                 "test_carving", "test_crossed_strokes", "test_first_obstruction"):
        # The CLI can print diagnostics between the test name and the result.
        ran = any(line.startswith(case + " (") and " ... skipped" not in line for line in output.splitlines())
        require(ran, f"Missing installed Craft case {case}")
    # These examples bind the installed libraries. Keep the checkout and
    # other examples off their import path, including in worker processes.
    for example, modules in (("bellport", ("test_spatial", "test_passage")),
                             ("surface-review", ("test_slipway",))):
        folder = work / example
        source = ROOT / "examples" / example
        for parent in (source, source / "steps"):
            if parent.is_dir():
                dest = folder / parent.relative_to(source)
                dest.mkdir()
                for script_path in parent.glob("*.py"):
                    shutil.copyfile(script_path, dest / script_path.name)
        output = run(python, "-IB", "-m", "unittest", "discover", "-v", "-s", folder)
        print(output, flush=True)
        for module in modules:
            require(f"({module}." in output, f"Missing installed suite {module}")
    smoke_cli(bundle, version, work, run, script("via"), script("via-cavern"), python)
    # Pillow is optional for the drawings. Exercise the base install above before adding it.
    subprocess.run(["uv", "pip", "install", "--no-config", "--python", python,
                    "--only-binary", ":all:", "Pillow>=10.1"], cwd=work, check=True)
    output = run(python, "-IB", ROOT / "tools/check_appearance.py", timeout=600)
    print(output, flush=True)
    require("PASS 70/70 Appearance vectors" in output, "Incomplete installed Appearance suite")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    wheel = parser.parse_args().wheel.resolve()
    require(wheel.is_file() and wheel.suffix == ".whl", f"Expected a local wheel, got {wheel}")
    with tempfile.TemporaryDirectory(prefix="via-wheel-") as tmp:
        work = Path(tmp).resolve()
        require(not work.is_relative_to(ROOT), "Choose a temporary folder outside the checkout")
        smoke_wheel(wheel, work)
    print(f"PASS {wheel.name}")


if __name__ == "__main__":
    main()
