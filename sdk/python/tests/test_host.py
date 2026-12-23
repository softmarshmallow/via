"""Exercise the host against the installed wheel, or the local compiler under tools/check_python."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import via  # noqa: E402
from via import host  # noqa: E402


class Host(unittest.TestCase):
    def test_missing_wheel_never_falls_back_to_path(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(via, "runtime_path", return_value=Path(tmp)):
            with self.assertRaises(FileNotFoundError):
                host.check("candidate")

    def test_interrupted_process_is_reaped(self):
        with patch("subprocess.Popen") as start:
            child = start.return_value.__enter__.return_value
            child.communicate.side_effect = [KeyboardInterrupt, (b"", b"")]
            with patch.object(via, "runtime_path", return_value=Path(".")):
                with self.assertRaises(KeyboardInterrupt):
                    host.check("candidate")
            child.terminate.assert_called_once()
            self.assertEqual(child.communicate.call_count, 2)


class AuthoringLibraries(unittest.TestCase):
    def setUp(self):
        # A wheel-shaped fixture works even in the checkout's editable SDK.
        package = Path(self.enterContext(tempfile.TemporaryDirectory())) / "via"
        self.runtime = package / "_runtime"
        self.marker = self.runtime / "via-distribution.json"
        self.runtime.mkdir(parents=True)
        self.enterContext(patch.object(via, "__file__", str(package / "__init__.py")))
        self.enterContext(patch.object(via, "__path__", [str(package)]))
        self.enterContext(patch.dict(sys.modules))
        for name in list(sys.modules):
            if name == "via._runtime" or name.startswith("via._runtime."):
                del sys.modules[name]
        self.marker.write_text('{"format":"via-distribution-1","runtime":"wheel"}', encoding="utf-8")

    def test_only_public_ids_share_class_identity(self):
        before = list(sys.path)
        # Populate the whole fixture before import. A new directory can share
        # the timestamp of a previously cached directory listing.
        names = ("review.geometry", "land.contact", "review.surfaces", "masonry.boundary",
                 "appearance.measure", "appearance.transfer", "appearance.painted_wood", "appearance.recovery",
                 "appearance.delivery", "appearance.placement")
        for name in names:
            path = self.runtime.joinpath("lib", *name.split(".")).with_suffix(".py")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("class Part: pass\n", encoding="utf-8")
        for name in names:
            module = via.library(name)
            self.assertIs(module.Part, via.library(name).Part)
        for name in ("../review/geometry", "land", "land.test_contact", "review.checks",
                     "appearance.frame", "appearance.geometry", "appearance.visibility", "os", ""):
            with self.assertRaisesRegex(ValueError, "library"):
                via.library(name)
        self.assertEqual(before, sys.path)

    def test_missing_module_and_incompatible_distribution(self):
        with self.assertRaisesRegex(FileNotFoundError, "land.contact"):
            via.library("land.contact")
        for value in ('{"format":"via-distribution-2","runtime":"wheel"}',
                      '{"format":"via-distribution-1","runtime":"archive"}'):
            self.marker.write_text(value, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "via-distribution-1"):
                via.library("land.contact")
        self.marker.unlink()
        with self.assertRaises(FileNotFoundError):
            via.library("land.contact")


class FordHost(unittest.TestCase):
    def setUp(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="Via \u03c0 ")))
        self.enterContext(patch.dict(os.environ, VIA_CONFIG_DIR=str(work / "config")))
        (work / "config").mkdir()
        os.environ.pop("VIA_LIB", None)
        exe = "via.exe" if os.name == "nt" else "via"
        try:
            runtime = via.runtime_path()
        except FileNotFoundError:
            # The editable SDK lacks native resources. Only emulate these in a checkout.
            if not (ROOT / "via").is_dir():
                raise
            source = ROOT.parents[1]
            binary = Path(os.environ.get("VIA_BIN", source / "target/release" / exe))
            if not binary.is_file():
                self.skipTest("build via-cli or run tools/dist/smoke_wheel.py")
            os.environ["VIA_LIB"] = str(source / "lib")
            runtime = work / "runtime"
            (runtime / "bin").mkdir(parents=True)
            shutil.copy(binary, runtime / "bin" / exe)
            self.enterContext(patch.object(via, "runtime_path", return_value=runtime))
        else:
            source = runtime
        self.binary = runtime / "bin" / exe
        self.world = shutil.copytree(source / "examples/ford", work / "ford") / "world.toml"
        self.work = work

    def direct(self, out):
        return subprocess.run([self.binary, "build", self.world, "--out", out, "--json"],
                              capture_output=True, timeout=30)

    def test_edit_and_restore_match_the_cli(self):
        direct = self.work / "direct"
        reference = self.direct(direct)
        self.assertEqual(reference.returncode, 0, reference.stderr)
        base = host.build(self.world, out=self.work / "base", store=self.work / "cache")
        self.assertEqual(base.id, json.loads((direct / "manifest.json").read_bytes())["id"])
        self.assertEqual(base.diagnostics, json.loads(reference.stdout))
        moved = host.build(self.world, out=self.work / "moved", changes=["downstream"], against=base.path)
        self.assertNotEqual(moved.id, base.id)
        self.assertEqual(json.loads((moved.path / "changes.json").read_bytes())["against"]["id"], base.id)
        self.assertEqual(host.check(base.path).manifest, base.manifest)
        self.assertEqual(host.build(self.world, out=moved.path).id, base.id)

    def test_failed_build_reports_the_cli_diagnostics(self):
        self.world.write_text("[field.", encoding="utf-8")
        direct = self.direct(self.work / "bad")
        with self.assertRaises(host.CommandError) as caught:
            host.build(self.world, out=self.work / "candidate")
        self.assertEqual(caught.exception.returncode, direct.returncode)
        self.assertEqual(caught.exception.diagnostics, json.loads(direct.stdout))
        self.assertIn("world.toml", caught.exception.stderr)

    def test_corrupt_output_refused(self):
        build = host.build(self.world, out=self.work / "base")
        (build.path / "features.json").write_bytes(b"{}")
        with self.assertRaises(host.CommandError) as caught:
            host.check(build.path)
        self.assertTrue(any(d["file"] == "features.json" for d in caught.exception.diagnostics["diagnostics"]))

    def test_timeout_does_not_publish_a_result(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            host.build(self.world, out=self.work / "cancelled", timeout=0)
