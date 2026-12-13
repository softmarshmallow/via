"""Exercise the archive input rules offline on every runner."""

import hashlib
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import package


class PackageTest(unittest.TestCase):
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

    def test_runtime_member_selection(self):
        for member in ("bin/python3.12", "python.exe", "lib/python3.12/site.py", "Lib/site.py"):
            self.assertTrue(package.runtime_member(tarfile.TarInfo("python/" + member)))
        for member in ("bin/pip3.12", "share/terminfo/N/NCR", "Scripts/pip.exe",
                       "Lib/site-packages/example.pth", "lib/python3.12/site-packages/pip"):
            self.assertFalse(package.runtime_member(tarfile.TarInfo("python/" + member)))
        for member in ("other/file", "python/../outside"):
            with self.assertRaisesRegex(ValueError, "Unexpected interpreter"):
                package.runtime_member(tarfile.TarInfo(member))
