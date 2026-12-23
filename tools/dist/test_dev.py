"""Local packaging regressions. Real installs also exercise the disposable worker."""

import tempfile
import unittest
from pathlib import Path

import dev


class DevelopmentTest(unittest.TestCase):
    def test_appearance_wheel_inputs(self):
        files = {"examples/appearance/rail/rail.py", "examples/appearance/rail/art/ash.png",
                 "examples/appearance/landing/landing.py", "examples/appearance/USAGE.md",
                 "examples/appearance/landing/steps/row.py", "examples/appearance/studio.py"}
        self.assertEqual(dev.select(files, files), sorted(files))
        for path in ("landing/build/step.py", "tmp.py", "rail/art/private.png", "rail/test_versions.py"):
            name = "examples/appearance/" + path
            with self.assertRaisesRegex(ValueError, "Ineligible"):
                dev.select({name}, [name])
        sources = {key: "digest" for key in files}
        installed = {"via/_runtime/" + name: value for name, value in sources.items()}
        dev.check_sources(sources, installed)
        with self.assertRaisesRegex(ValueError, "ash.png"):
            dev.check_sources(sources, {**installed, "via/_runtime/examples/appearance/rail/art/ash.png": "wrong"})

    def test_wrong_or_missing_library_even_when_the_sdk_agrees(self):
        sources = {"lib/review/geometry.py": "1", "sdk/python/via/host.py": "2",
                   "engines/godot/addons/via_loader/loader.gd": "3"}
        installed = {"via/_runtime/lib/review/geometry.py": "1", "via/host.py": "2",
                     "via/_runtime/integrations/godot/addons/via_loader/loader.gd": "3"}
        dev.check_sources(sources, installed)
        for path in installed:
            with self.assertRaisesRegex(ValueError, path):
                dev.check_sources(sources, {**installed, path: "wrong"})
            with self.assertRaisesRegex(ValueError, path):
                dev.check_sources(sources, {k: v for k, v in installed.items() if k != path})

    def test_new_files_must_be_explicit(self):
        new = {"sdk/python/viasdk/probe.py", "lib/review/probe.py"}
        with self.assertRaisesRegex(ValueError, "--include lib/review/probe.py") as error:
            dev.select(new, [])
        self.assertIn("--include sdk/python/viasdk/probe.py", str(error.exception))
        self.assertEqual(dev.select(new, sorted(new)), sorted(new))
        for name in ("../secret", "sdk/python/via/.env", "other/a.py", "lib/x.pem"):
            with self.assertRaises(ValueError):
                dev.select({name}, [name])

    def test_craft_wheel_inputs(self):
        files = {"examples/craft/rail.py", "examples/craft/finishes/oak.png",
                 "examples/craft/USAGE.md", "examples/craft/viewer/project.godot"}
        self.assertEqual(dev.select(files, files), sorted(files))
        for path in ("readme.md", "build/extra.py", "viewer/notes.gd", "previews/card.webp"):
            name = "examples/craft/" + path
            with self.assertRaisesRegex(ValueError, "Ineligible"):
                dev.select({name}, [name])
        sources = {key: "digest" for key in files}
        installed = {"via/_runtime/" + name: digest for name, digest in sources.items()}
        dev.check_sources(sources, installed)
        with self.assertRaisesRegex(ValueError, "rail.py"):
            dev.check_sources(sources, {**installed, "via/_runtime/examples/craft/rail.py": "old"})

    def test_worker_bytes_match_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("host", "worker"):
                (root / name / "via").mkdir(parents=True)
                (root / name / "via/__init__.py").write_bytes(b"old")
            host = dev.sdk_files(root / "host")
            dev.compare(host, dev.sdk_files(root / "worker"))
            for name in ("__init__.py", "new.py"):
                path = root / "worker/via" / name
                prior = path.read_bytes() if path.exists() else None
                path.write_bytes(b"new")
                with self.assertRaisesRegex(ValueError, name):
                    dev.compare(host, dev.sdk_files(root / "worker"))
                if prior:
                    path.write_bytes(prior)

    def test_warm_store_rechecks_the_actual_sdk_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            site, cached = Path(tmp) / "host", Path(tmp) / "store/sdk/digest"
            dev.check_cached_sdk(site, cached)  # No step has run yet.
            for folder in (site, cached):
                (folder / "viasdk").mkdir(parents=True)
                (folder / "viasdk/_kit.py").write_bytes(b"original")
            with self.assertRaisesRegex(ValueError, "Incomplete cached SDK"):
                dev.check_cached_sdk(site, cached)
            (cached / ".complete").touch()
            dev.check_cached_sdk(site, cached)
            (cached / "viasdk/_kit.py").write_bytes(b"stale")
            with self.assertRaisesRegex(ValueError, "_kit.py"):
                dev.check_cached_sdk(site, cached)

    def test_craft_stays_on_the_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            site, cached = Path(tmp) / "host", Path(tmp) / "store/sdk/digest"
            for path in (site / "via/host.py", site / "via/craft/shapes.py",
                         cached / "via/host.py", cached / ".complete"):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"same")
            dev.check_cached_sdk(site, cached)
            (cached / "via/craft").mkdir()
            (cached / "via/craft/shapes.py").write_bytes(b"same")
            with self.assertRaisesRegex(ValueError, "via/craft/shapes.py"):
                dev.check_cached_sdk(site, cached)

    def test_unlisted_appearance_drawing_stops_the_build(self):
        folder = "examples/appearance/rail/"
        dev.check_listed([folder + "test_new.py", folder + "teal/close/rail.gltf", "examples/appearance/build/a.png"])
        for name in ("helper.py", "art/oak.png"):
            with self.assertRaisesRegex(ValueError, name):
                dev.check_listed([folder + name])

    def test_same_version_edits_separate_stores(self):
        sources = {"lib/k.py": "1", "bin/via": "2"}
        first = dev.fingerprint(sources)
        self.assertEqual(first, dev.fingerprint(dict(reversed(sources.items()))))
        for other in ({"lib/k.py": "1"}, {**sources, "bin/via": "3"},
                      {**sources, "lib/new.py": "4"}, {**sources, "profile": "dev"}):
            self.assertNotEqual(first, dev.fingerprint(other))
