"""Exercise the archive input rules offline on every runner."""

import hashlib
import os
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import build_wheel
import package
from smoke_gltf import installed_exporter


class PackageTest(unittest.TestCase):
    def test_wheel_excludes_unlisted_appearance_drawings(self):
        with tempfile.TemporaryDirectory() as tmp:
            example = "via/_runtime/examples/appearance/rail"
            archive = Path(tmp) / "bad.whl"
            with zipfile.ZipFile(archive, "w") as out:
                out.writestr(example+"/art/private.png", b"not a selected input")
            with zipfile.ZipFile(archive) as wheel, self.assertRaisesRegex(ValueError, "Unexpected"):
                build_wheel.verify_inputs(wheel, {})

    def test_one_runtime_and_one_locked_wheel_per_target(self):
        self.assertEqual(set(package.TARGETS), {
            (system, arch) for system in ("linux", "macos", "windows")
            for arch in ("aarch64", "x86_64")
        })
        versions, hashes = set(), set()
        for _, platform, digest in package.TARGETS.values():
            version, wheel = package.numpy_wheel(platform)
            versions.add(version)
            self.assertRegex(digest, r"^[a-f0-9]{64}$")
            self.assertRegex(wheel["hash"], r"^sha256:[a-f0-9]{64}$")
            hashes.update((digest, wheel["hash"].split(":")[1]))
        self.assertEqual(len(versions), 1)
        self.assertEqual(len(hashes), 12)
        with self.assertRaisesRegex(ValueError, "unique locked"):
            package.numpy_wheel("missing")

    def test_bad_cache_and_download_fail_before_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "runtime"
            digest = hashlib.sha256(b"expected").hexdigest()
            url = "https://example.invalid/runtime"
            path.write_bytes(b"changed")
            with patch("package.subprocess.run") as download:
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    package.fetch(folder, path.name, url, digest)
                download.assert_not_called()
                path.unlink()
                download.side_effect = lambda args, **kw: args[-2].write_bytes(b"bad")
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    package.fetch(folder, path.name, url, digest)
                self.assertFalse(path.exists())

    def test_exporters_are_required_runtime_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("via", "via-terrain"):
                (folder / name).write_bytes(b"binary")
            root = folder / "runtime"
            package.copy_inputs(root, folder, False)
            for name in ("engines/gltf/export.py", "engines/usd/export.py"):
                exporter = root / name
                self.assertEqual(exporter.read_bytes(), (package.ROOT / name).read_bytes())
                self.assertEqual(list(exporter.parent.iterdir()), [exporter])  # its tests stay behind

    def test_craft_and_appearance_drawings_are_wheel_only(self):
        before = dict(package.runtime_inputs())
        wheel = dict(package.runtime_inputs(wheel=True))
        self.assertFalse(any(k.startswith(("examples/craft/", "examples/appearance/")) for k in before))
        self.assertEqual({k: wheel[k] for k in before}, before)
        extra = set(wheel) - set(before)
        appearance = {k for k in extra if k.startswith("examples/appearance/")}
        self.assertEqual(appearance, set(package.APPEARANCE_FILES))
        self.assertTrue({"examples/appearance/studio.py", "examples/appearance/rail/rail.py",
                         "examples/appearance/landing/landing.py"} <= appearance)
        self.assertEqual(sum(k.endswith(".png") for k in appearance), 8)
        tracked = package.command("git", "ls-files", "-z", "--", "examples/appearance").split("\0")
        # Each tracked drawing needs a decision. A name missing from the list never reaches the wheel.
        self.assertEqual({k for k in tracked if k and k not in appearance and "/test_" not in k},
                         {"examples/appearance/rail/README.md"})
        self.assertTrue({"examples/craft/author.py", "examples/craft/counter.toml",
                         "examples/craft/finishes/cinder.png", "examples/craft/test_craft.py",
                         "examples/craft/viewer/project.godot", "examples/craft/viewer/preview.gd",
                         "examples/craft/viewer/capture.gd"} <= extra)
        for name in extra - appearance:
            self.assertRegex(name, r"^examples/craft/([^/]+\.py|finishes/[^/]+\.png|USAGE\.md|"
                                   r"counter\.toml|viewer/(project\.godot|capture\.gd|preview\.gd))$")

    def test_native_craft_geometry_only_accompanies_drawings(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("via", "via-terrain", "via-craft"):
                (folder / name).write_bytes(name.encode())
            for kind in ("wheel", "archive"):
                root = folder / kind
                package.copy_inputs(root, folder, False, wheel=kind == "wheel")
                program = root / "bin/via-craft"
                if kind == "wheel":
                    self.assertEqual(program.read_bytes(), b"via-craft")
                else:
                    self.assertFalse(program.exists())

    def test_exporter_must_be_inside_the_installation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            bundle = root / "bundle"
            script = bundle / "engines/gltf/export.py"
            with self.assertRaisesRegex(ValueError, "Missing"):
                installed_exporter(bundle)
            script.parent.mkdir(parents=True)
            script.touch()
            self.assertEqual(installed_exporter(bundle), script)
            if os.name != "nt":  # symlinks can require privileges on Windows
                script.rename(root / "outside.py")
                script.symlink_to(root / "outside.py")
                with self.assertRaisesRegex(ValueError, "external"):
                    installed_exporter(bundle)

    def test_wheel_rejects_missing_or_modified_input(self):
        name = "via/_runtime/engines/gltf/export.py"
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(Path(tmp) / "test.whl", "w") as wheel:
                inputs = {name: package.ROOT / "engines/gltf/export.py"}
                with self.assertRaisesRegex(ValueError, name):
                    build_wheel.verify_inputs(wheel, inputs)
                wheel.writestr(name, b"wrong script")
                with self.assertRaisesRegex(ValueError, name):
                    build_wheel.verify_inputs(wheel, inputs)

    def test_wheel_rejects_unlisted_drawing(self):
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(Path(tmp) / "test.whl", "w") as wheel:
                wheel.writestr("via/_runtime/examples/craft/draft.py", b"")
                with self.assertRaisesRegex(ValueError, "draft.py"):
                    build_wheel.verify_inputs(wheel, {})

    def test_runtime_member_selection(self):
        for member in ("bin/python3.12", "python.exe", "lib/python3.12/site.py", "Lib/site.py"):
            self.assertTrue(package.runtime_member(tarfile.TarInfo("python/" + member)))
        for member in ("bin/pip3.12", "share/terminfo/N/NCR", "Scripts/pip.exe",
                       "Lib/site-packages/example.pth", "lib/python3.12/site-packages/pip"):
            self.assertFalse(package.runtime_member(tarfile.TarInfo("python/" + member)))
        for member in ("other/file", "python/../outside"):
            with self.assertRaisesRegex(ValueError, "Unexpected interpreter"):
                package.runtime_member(tarfile.TarInfo(member))
