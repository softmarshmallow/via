"""Run the approved Appearance vectors through an installed wheel and its editable drawings."""

import argparse
from collections import Counter
from hashlib import sha256
from importlib import util
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest

import via


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path("spec/vectors/appearance")
DRAWING = Path("examples/appearance")
EXPECTED = dict(frame=8, visibility=8, distance=4, transfer=11, rail=15,
                recovery=7, interruption=5, placement=12)


class Results(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.passed = {}

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.setdefault(test.id().split(".")[-1], []).append(test.id())


def observations(rows, passed):
    # A few tests check several related rows together. Others use the vector name.
    groups = dict(rail_recolour="recolour_undercoat_and_wood_swap",
                  rail_wood_swap="recolour_undercoat_and_wood_swap",
                  rail_undercoat="recolour_undercoat_and_wood_swap",
                  rail_missing_end="rail_missing_end_and_unregistered_mask",
                  rail_unregistered_mask="rail_missing_end_and_unregistered_mask")
    extra = {"frame": "original_coordinates", "visibility": "directional_visibility",
             "distance": "boundary_distance"}
    result = {}
    for name, family in sorted(rows.items()):
        method = {"visibility": "reference_vectors", "distance": "distance_vectors"}.get(
            family, groups.get(name, name))
        methods = [method] + ([extra[family]] if family in extra else [])
        tests = []
        for key in methods:
            if "test_"+key not in passed:
                raise SystemExit(f"Missing passing observation for {name} in test_{key}")
            tests.extend(passed["test_"+key])
        result[name] = dict(family=family, tests=tests)
    return result


def check(work):
    runtime = via.runtime_path()
    if not runtime.is_relative_to(Path(sys.prefix).resolve()):
        raise SystemExit("Run with the isolated interpreter of an installed Via wheel.")
    os.environ.update(VIA_CONFIG_DIR=str(work / "profile"), VIA_DEV_STORE=str(work / "store"))
    rows, inputs = {}, {}
    (work / FIXTURES).mkdir(parents=True)
    for source in sorted((ROOT / FIXTURES).glob("*.toml")):
        data = source.read_bytes()
        (work / FIXTURES / source.name).write_bytes(data)
        inputs[source.name] = sha256(data).hexdigest()
        for name, row in tomllib.loads(data.decode())["vector"].items():
            if name in rows:
                raise SystemExit(f"Duplicate vector {name}")
            rows[name] = row["family"]
    if Counter(rows.values()) != EXPECTED:
        raise SystemExit(f"Unexpected vector inventory {Counter(rows.values())}")

    # Keep the fixture paths intact. The checkout supplies assertions only.
    # Relative library imports must resolve to the installed package.
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    package = via.library("appearance.measure").__package__
    library = work / "lib/appearance"
    library.mkdir(parents=True)
    for source in sorted((ROOT / "lib/appearance").glob("test_*.py")):
        path = shutil.copyfile(source, library / source.name)
        spec = util.spec_from_file_location(package+"."+source.stem, path)
        module = util.module_from_spec(spec)
        spec.loader.exec_module(module)
        suite.addTests(loader.loadTestsFromModule(module))
    shutil.copytree(runtime / DRAWING, work / DRAWING)
    for folder in (Path("sdk/python/tests"), DRAWING / "rail", DRAWING / "landing", DRAWING):
        dest = work / folder
        dest.mkdir(exist_ok=True, parents=True)
        pattern = "test_appearance.py" if folder.name == "tests" else "test_*.py"
        for test in sorted((ROOT / folder).glob(pattern)):
            shutil.copyfile(test, dest / test.name)
        sys.path.insert(0, str(dest))
        for path in sorted(dest.glob(pattern)):
            suite.addTests(loader.loadTestsFromName(path.stem))
    run = unittest.TextTestRunner(resultclass=Results).run(suite)
    if not run.wasSuccessful() or run.skipped:
        raise SystemExit(f"Appearance checks incomplete. Skips {run.skipped}")
    results = observations(rows, run.passed)
    print(f"PASS {len(results)}/{sum(EXPECTED.values())} Appearance vectors in {run.testsRun} tests")
    marker = json.loads((runtime / "via-distribution.json").read_bytes())
    return dict(sdk=via.__version__, fingerprint=marker.get("local", {}).get("fingerprint"),
                fixtures=inputs, counts=EXPECTED, tests=run.testsRun, vectors=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="via-appearance-") as folder:
        report = check(Path(folder))
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
