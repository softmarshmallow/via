"""Exercise distribution assembly without a network, Git tag or native build."""

import hashlib
import io
import json
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

import package
import release

COMMIT = "a" * 40


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "dist"

    def records(self):
        for os, arch in package.TARGETS:
            folder = self.root / f"record-{os}-{arch}"
            folder.mkdir()
            path = folder / f"{os}-{arch}.json"
            record = {"system": {"os": os, "arch": arch}, "milestone": 7, "cases": {"case": {}}}
            path.write_bytes(json.dumps(record).encode())
        return path, record

    def archives(self, **overrides):
        version = package.workspace_version()
        for os, arch in package.TARGETS:
            folder = self.root / f"archive-{os}-{arch}"
            folder.mkdir()
            path = folder / package.archive_name(version, os, arch)
            cpu = "arm64" if arch == "aarch64" else "x64"
            name = f"via-v{version}-{os}-{cpu}/via-distribution.json"
            _, platform, python_hash = package.TARGETS[os, arch]
            numpy, wheel = package.numpy_wheel(platform)
            marker = json.dumps({
                "format": "via-distribution-1", "version": version, "commit": COMMIT,
                "os": os, "arch": cpu, "python": package.PYTHON, "python_build": package.BUILD,
                "python_sha256": python_hash, "numpy": numpy,
                "numpy_sha256": wheel["hash"].removeprefix("sha256:"), **overrides,
            }).encode()
            if os == "windows":
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr(name, marker)
            else:
                with tarfile.open(path, "w:gz") as archive:
                    member = tarfile.TarInfo(name)
                    member.size = len(marker)
                    archive.addfile(member, io.BytesIO(marker))
        return path

    def test_record_names_systems_and_cases_must_match(self):
        path, record = self.records()
        release.check_records(self.root)
        for change in ({"system": {}}, {"cases": {"other": {}}}, {"milestone": 6}):
            path.write_bytes(json.dumps(record | change).encode())
            with self.assertRaises(ValueError):
                release.check_records(self.root)
        path.rename(path.with_name("other.json"))
        with self.assertRaisesRegex(ValueError, "expected only"):
            release.check_records(self.root)

    def test_six_original_archives_and_checksums(self):
        self.archives()
        release.assemble(self.root, self.out, COMMIT)
        info = json.loads((self.out / "release.json").read_bytes())
        self.assertEqual(info["commit"], COMMIT)
        self.assertEqual(len(info["archives"]), 6)
        checks = (self.out / "SHA256SUMS").read_text().splitlines()
        self.assertEqual(len(checks), 7)
        for line in checks:
            sha, name = line.split("  ")
            contents = (self.out / name).read_bytes()
            self.assertEqual(sha, hashlib.sha256(contents).hexdigest())
            if name != "release.json":
                self.assertEqual(contents, next(self.root.glob(f"archive-*/{name}")).read_bytes())

    def test_mixed_commits_are_rejected_before_copying(self):
        self.archives(commit="b" * 40)
        with self.assertRaisesRegex(ValueError, "commit"):
            release.assemble(self.root, self.out, COMMIT)
        self.assertFalse(self.out.exists())

    def test_unpinned_runtime_is_rejected(self):
        self.archives(numpy_sha256="b" * 64)
        with self.assertRaisesRegex(ValueError, "numpy_sha256"):
            release.assemble(self.root, self.out, COMMIT)

    def test_missing_upload_or_extra_file_fails(self):
        path = self.archives()
        path.with_name("unwanted").touch()
        with self.assertRaisesRegex(ValueError, "expected only"):
            release.assemble(self.root, self.out, COMMIT)
        path.parent.rename(self.root / "other")
        with self.assertRaisesRegex(ValueError, "missing"):
            release.assemble(self.root, self.out, COMMIT)
